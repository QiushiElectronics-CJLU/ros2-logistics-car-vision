# Purpose: display estimated SLAM occupancy on a 5x5 field grid with an explicitly separate simulation start alignment.
import argparse
from collections import deque
import json
import math
from pathlib import Path
import signal
import time
import tkinter as tk
import numpy as np
from PIL import Image, ImageTk
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid
from std_msgs.msg import String
from map_view_geometry import FieldView, image_affine


def planar_pose(message):
    """Extract x/y meters and planar yaw radians from a PoseStamped message."""
    p, q = message.pose.position, message.pose.orientation
    return (p.x, p.y, math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z)))


def stamp_ns(message):
    """Return the exact integer ROS timestamp of message for same-estimate frame alignment."""
    return message.header.stamp.sec*1000000000 + message.header.stamp.nanosec


class MapViewer:
    """Own one ROS observer and one Tk window; drawing never supplies input to the estimator or controller."""

    def __init__(self, root, node, evidence=None, view_config=None):
        """Create Tk controls and ROS subscriptions; evidence saves checks and view_config supplies display-only field/start data."""
        self.root, self.node, self.evidence = root, node, evidence
        self.field = FieldView(view_config)
        self.local_history = deque(maxlen=200)
        self.grid = self.pose = self.field_pose = self.photo = None
        self.path = deque(maxlen=3000)
        self.status = {}
        self.map_count = self.pose_count = 0
        self.map_arrival = self.pose_arrival = self.status_arrival = 0.
        self.dirty = True
        self.zoom = 1.
        self.offset = [0., 0.]
        self.drag = None
        root.title('SLAM 实时建图')
        root.geometry('1080x760')
        root.minsize(760, 520)
        root.configure(bg='#eef2f6')
        root.option_add('*Font', ('WenQuanYi Micro Hei', 11))
        bar = tk.Frame(root, bg='#10283f', padx=20, pady=13)
        bar.pack(fill='x')
        tk.Label(bar, text='SLAM 实时建图', bg='#10283f', fg='white', font=('WenQuanYi Micro Hei', 19, 'bold')).pack(side='left')
        tk.Button(bar, text='显示整场', command=self.fit, relief='flat', padx=14).pack(side='right')
        tk.Button(bar, text='−', command=lambda: self.change_zoom(.8), relief='flat', padx=12).pack(side='right', padx=8)
        tk.Button(bar, text='+', command=lambda: self.change_zoom(1.25), relief='flat', padx=12).pack(side='right')
        self.message = tk.StringVar(value='等待 SLAM 地图…')
        tk.Label(root, textvariable=self.message, bg='#eef2f6', fg='#995b12', anchor='w', padx=20, pady=10).pack(fill='x')
        content = tk.Frame(root, bg='#eef2f6')
        content.pack(fill='both', expand=True, padx=16)
        self.canvas = tk.Canvas(content, bg='#d8dee5', highlightthickness=0)
        self.canvas.pack(side='left', fill='both', expand=True)
        panel = tk.Frame(content, bg='white', padx=18, pady=18, width=245)
        panel.pack(side='right', fill='y', padx=(12, 0))
        panel.pack_propagate(False)
        self.details = tk.StringVar(value='等待位姿…')
        tk.Label(panel, text='估计结果', bg='white', fg='#10283f', font=('WenQuanYi Micro Hei', 14, 'bold')).pack(anchor='w')
        tk.Label(panel, textvariable=self.details, justify='left', anchor='nw', bg='white', fg='#34455a', wraplength=205).pack(fill='x', pady=15)
        tk.Label(panel, text='深色：占据 / 障碍\n白色：空闲 · 灰色：未知\n蓝色箭头：位置 / 朝向\n青色线条：估计轨迹\n蓝色虚框：启停区\n橙色圆圈：起点预设', justify='left', bg='white', fg='#34455a', font=('WenQuanYi Micro Hei', 10)).pack(anchor='w', pady=8)
        tk.Label(panel, text='滚轮缩放 · 拖动平移\n起点预设仅用于显示。', justify='left', bg='white', fg='#687a8e', font=('WenQuanYi Micro Hei', 10)).pack(anchor='w', pady=8)
        self.footer = tk.StringVar(value='场地坐标 · 左下角为原点 · 单位：米')
        tk.Label(root, textvariable=self.footer, bg='#eef2f6', fg='#52667c', anchor='w', padx=20, pady=10).pack(fill='x')
        self.canvas.bind('<Configure>', lambda event: self.invalidate())
        self.canvas.bind('<ButtonPress-1>', self.begin_drag)
        self.canvas.bind('<B1-Motion>', self.move_drag)
        self.canvas.bind('<Button-4>', lambda event: self.change_zoom(1.15))
        self.canvas.bind('<Button-5>', lambda event: self.change_zoom(1/1.15))
        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.VOLATILE)
        self.subscriptions = [node.create_subscription(OccupancyGrid, '/map', self.receive_map, qos),
                              node.create_subscription(PoseStamped, '/slam/local_pose', self.receive_pose, qos),
                              node.create_subscription(PoseStamped, '/slam/field_pose', self.receive_field, qos),
                              node.create_subscription(String, '/slam/status', self.receive_status, qos)]
        root.after(50, self.tick)

    def invalidate(self):
        """Schedule one redraw after a view or map change."""
        self.dirty = True

    def fit(self):
        """Reset pan and zoom to fit the fixed field boundary regardless of occupancy-map growth."""
        self.zoom, self.offset = 1., [0., 0.]
        self.invalidate()

    def change_zoom(self, multiplier):
        """Scale the current view by multiplier within bounded limits."""
        self.zoom = min(12., max(.25, self.zoom * multiplier))
        self.invalidate()

    def begin_drag(self, event):
        """Remember the canvas pointer coordinates from button event for panning."""
        self.drag = (event.x, event.y)

    def move_drag(self, event):
        """Pan by the pointer displacement in event without modifying world coordinates."""
        if self.drag:
            self.offset[0] += event.x - self.drag[0]
            self.offset[1] += event.y - self.drag[1]
            self.drag = (event.x, event.y)
            self.invalidate()

    def receive_map(self, message):
        """Accept only finite, bounded occupancy message in the same local frame used by the estimated pose."""
        info = message.info
        q = info.origin.orientation
        if message.header.frame_id != 'slam_map' or info.width <= 0 or info.height <= 0 or info.width * info.height > 4000000:
            return
        if len(message.data) != info.width * info.height or not math.isfinite(info.resolution) or info.resolution <= 0:
            return
        if abs(q.x) + abs(q.y) + abs(q.z) > 1e-6 or not all(math.isfinite(v) for v in (info.origin.position.x, info.origin.position.y)):
            return  # Current Cartographer grid is axis-aligned; do not silently draw a rotated origin incorrectly.
        self.grid = message
        self.map_count += 1
        self.map_arrival = time.monotonic()
        self.invalidate()

    def receive_pose(self, message):
        """Record finite estimated local body pose message and a bounded trajectory; never use simulator world poses."""
        p, q = message.pose.position, message.pose.orientation
        if message.header.frame_id != 'slam_map' or not all(math.isfinite(v) for v in (p.x, p.y, q.x, q.y, q.z, q.w)):
            return
        self.pose = message
        self.pose_count += 1
        self.pose_arrival = time.monotonic()
        self.local_history.append((stamp_ns(message), planar_pose(message)))
        self.try_confirm_alignment()
        if not self.path or math.hypot(p.x-self.path[-1][0], p.y-self.path[-1][1]) > .01:
            self.path.append((p.x, p.y))
        self.invalidate()

    def receive_field(self, message):
        """Accept finite field pose message; align the whole display only to an estimate with the identical timestamp."""
        if message.header.frame_id == 'race_map' and all(math.isfinite(v) for v in planar_pose(message)):
            self.field_pose = (message, time.monotonic())
            self.try_confirm_alignment()
            self.invalidate()

    def try_confirm_alignment(self):
        """Use fresh initialization status and an exact local/field timestamp match, avoiding moving-vehicle callback skew."""
        now = time.monotonic()
        if self.status.get('field_initialized') is not True or now-self.status_arrival >= 2:
            return
        if not self.field_pose or now-self.field_pose[1] >= 1:
            return
        message = self.field_pose[0]
        for stamp, pose in reversed(self.local_history):
            if stamp == stamp_ns(message):
                self.field.confirm(pose, planar_pose(message))
                self.invalidate()
                break

    def receive_status(self, message):
        """Read internal JSON status message without inferring that local-map coordinates are confirmed field coordinates."""
        try:
            status = json.loads(message.data)
            if isinstance(status, dict):
                self.status, self.status_arrival = status, time.monotonic()
                if status.get('field_initialized') is False:
                    self.field.confirmed = None
                    self.field_pose = None
                self.try_confirm_alignment()
                self.invalidate()
        except (ValueError, TypeError):
            pass

    def labels(self):
        """Update text and stale-data indicators using receive times, including when simulated time is paused."""
        now = time.monotonic()
        confirmed = self.status.get('field_initialized') is True and now-self.status_arrival < 2
        if not self.grid:
            state = '等待 SLAM 地图…'
        elif now-self.map_arrival > 2:
            state = '地图更新已暂停或数据中断 · 保留最后一帧'
        elif confirmed and self.field.confirmed is not None:
            state = '实时建图中 · 比赛坐标已完成初始对齐'
        elif self.field.confirmed is not None:
            state = '实时建图中 · 保留最近场地对齐，定位状态已过期'
        elif self.field.preset is not None:
            state = f'实时建图中 · 按蓝区{self.field.zone}仿真起点显示对齐，定位尚未确认'
        else:
            state = '实时建图中 · 等待场地对齐，暂不叠加局部地图'
        self.message.set(state)
        text = '场地显示坐标\n'
        shown = self.field.to_field(planar_pose(self.pose)) if self.pose else self.field.preset
        if shown is not None:
            text += f'x    {shown[0]:.3f} m\ny    {shown[1]:.3f} m\nyaw  {math.degrees(shown[2]):.1f}°\n'
            text += '算法已确认对齐\n' if confirmed and self.field.confirmed is not None else '显示参考，非有效下发坐标\n'
        else:
            text += '等待对齐\n'
        text += '\n局部 SLAM 坐标\n'
        if self.pose:
            p, q = self.pose.pose.position, self.pose.pose.orientation
            yaw = math.degrees(math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z)))
            text += f'({p.x:.3f}, {p.y:.3f}) m\nyaw  {yaw:.1f}°\n'
            if now-self.pose_arrival > 1:
                text += '位姿已暂停 / 过期\n'
        else:
            text += '等待位姿\n'
        text += '\n有效比赛坐标\n'
        if confirmed and self.field_pose and now-self.field_pose[1] < 1:
            m = self.field_pose[0]
            text += f'x    {m.pose.position.x:.3f} m\ny    {m.pose.position.y:.3f} m\n'
        else:
            text += '未确认或暂无有效输出\n'
        if self.grid:
            i = self.grid.info
            text += f'\n建图分辨率 {i.resolution*1000:.0f} mm\n更新帧数 {self.map_count}'
        self.details.set(text)

    def draw(self):
        """Render occupancy, trajectory and body heading through the same field transform, with a fixed 5-row/5-column overlay."""
        self.canvas.delete('all')
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        fw, fh = self.field.size
        ppm = max(1., min((width-100)/fw, (height-90)/fh)*self.zoom)
        left = (width-fw*ppm)/2 + self.offset[0]
        bottom = (height+fh*ppm)/2 + self.offset[1]

        def point(x, y):
            """Convert field x/y meters to canvas pixels with X right and Y up."""
            return left+x*ppm, bottom-y*ppm

        if self.grid and self.field.alignment is not None:
            info = self.grid.info
            values = np.array(self.grid.data, dtype=np.int16).reshape(info.height, info.width)
            pixels = np.where(values < 0, 174, 255-values*2.30).clip(0, 255).astype(np.uint8)
            affine = image_affine(self.field.alignment, (info.origin.position.x, info.origin.position.y),
                                  info.resolution, info.height, left, bottom, ppm)
            # Allocate only the visible viewport, even when the SLAM map grows or the user zooms in.
            image = Image.fromarray(np.flipud(pixels)).transform((max(1, width), max(1, height)),
                    Image.Transform.AFFINE, affine, resample=Image.Resampling.NEAREST, fillcolor=174)
            self.photo = ImageTk.PhotoImage(image)
            self.canvas.create_image(0, 0, image=self.photo, anchor='nw')
        self.canvas.create_rectangle(*point(0, fh), *point(fw, 0), outline='#405d78', width=2, tags='field_boundary')
        for index in range(6):
            x, y = fw*index/5, fh*index/5
            self.canvas.create_line(*point(x, 0), *point(x, fh), fill='#6c8196', dash=(3, 5), tags='field_grid')
            self.canvas.create_line(*point(0, y), *point(fw, y), fill='#6c8196', dash=(3, 5), tags='field_grid')
            self.canvas.create_text(*point(x, 0), text=f'\n{x:.2f}', anchor='n', fill='#18364b', tags='axis_label')
            self.canvas.create_text(point(0, y)[0]-8, point(0, y)[1], text=f'{y:.2f}', anchor='e', fill='#18364b', tags='axis_label')
        for row in range(5):
            for col in range(5):
                self.canvas.create_text(*point((col+.5)*fw/5, (row+.5)*fh/5), text=f'{row+1},{col+1}',
                                        fill='#64798c', tags='cell_label')
        for zone in self.field.zones:
            x, y = zone['lower_left_m']
            w, h = zone['size_m']
            self.canvas.create_rectangle(*point(x, y+h), *point(x+w, y), outline='#187aca', width=2, dash=(6, 3), tags='blue_zone')
            self.canvas.create_text(*point(x+w/2, y+h/2), text=zone['label'], fill='#1265aa', tags='zone_label')
        if self.field.preset:
            x, y = point(*self.field.preset[:2])
            self.canvas.create_oval(x-10, y-10, x+10, y+10, outline='#d78215', width=2, tags='start_preset')
        if self.field.alignment is not None and len(self.path) > 1:
            self.canvas.create_line(*[v for p in self.path for v in point(*self.field.to_field((*p, 0))[:2])], fill='#089ca4', width=2, tags='trajectory')
        shown = self.field.to_field(planar_pose(self.pose)) if self.pose else None
        if shown is not None:
            x, y = point(*shown[:2])
            yaw = shown[2]
            self.canvas.create_oval(x-5, y-5, x+5, y+5, fill='#1684eb', outline='white', width=2)
            self.canvas.create_line(x, y, x+25*math.cos(yaw), y-25*math.sin(yaw), arrow='last', fill='#1684eb', width=4, tags='body_heading')
        if not self.grid:
            self.canvas.create_text(width/2, 16, text='等待建图数据 · 起点圆圈为仿真摆放预设', fill='#52667c', anchor='n')
        elif self.field.alignment is None:
            self.canvas.create_text(width/2, 16, text='等待场地坐标对齐', fill='#995b12', anchor='n')
        self.footer.set(f'场地 {fw:g} × {fh:g} m · 5行 × 5列 · 每格 {fw/5:.2f} × {fh/5:.2f} m · 左下角(0,0)，X向右 / Y向上')

    def tick(self):
        """Process a bounded number of queued ROS callbacks and redraw at no more than 5 Hz on the UI thread."""
        try:
            for _ in range(8):
                rclpy.spin_once(self.node, timeout_sec=0)
            self.labels()
            if self.dirty:
                self.draw()
                self.dirty = False
            self.root.after(200, self.tick)
        except (ExternalShutdownException, KeyboardInterrupt):
            self.root.destroy()

    def save_evidence(self):
        """Save received counts and rendered canvas data under the optional test evidence directory."""
        if not self.evidence:
            return
        self.evidence.mkdir(parents=True, exist_ok=True)
        result = dict(map_count=self.map_count, pose_count=self.pose_count, path_points=len(self.path),
                      state=self.message.get(), frame=self.grid.header.frame_id if self.grid else None,
                      field_grid=[5, 5], field_size_m=self.field.size, start_zone=self.field.zone,
                      display_alignment=self.field.alignment, confirmed_alignment=self.field.confirmed is not None,
                      displayed_pose_m_rad=self.field.to_field(planar_pose(self.pose)) if self.pose else None)
        (self.evidence/'viewer.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        self.canvas.postscript(file=str(self.evidence/'canvas.ps'), colormode='color')


def main():
    """Open a live ROS map window; optional --exit-after/--evidence make a bounded UI smoke test without changing algorithm inputs."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--exit-after', type=float, default=0)
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--view-config', type=Path, help='Display-only field layout and simulation blue-zone start pose')
    args = parser.parse_args()
    rclpy.init()
    node = rclpy.create_node('car26_slam_map_viewer')
    root = tk.Tk()
    viewer = MapViewer(root, node, args.evidence, args.view_config)
    signal.signal(signal.SIGTERM, lambda signum, frame: root.quit())
    signal.signal(signal.SIGINT, lambda signum, frame: root.quit())
    if args.exit_after > 0:
        root.after(round(args.exit_after*1000), root.quit)
    try:
        root.mainloop()
        viewer.save_evidence()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
        try:
            root.destroy()
        except tk.TclError:
            pass


if __name__ == '__main__':
    main()
