# Purpose: infer a virtual disc center from current YOLO material centers and short stability windows.
import math
from itertools import permutations

from ..communication.protocol import BLOCK_CODES

DEFAULTS = dict(stable_frames=3, stability_px=6.0, angle_tolerance_deg=8.0,
                minimum_edge_px=20.0, maximum_frame_gap_s=0.25)


# ***
# 函数名字：validate_material_settings
# 函数作用：校验物块几何推算和短帧稳定窗口的现场参数。
# 参数意义与范围：settings：可缺省DEFAULTS各字段的字典；稳定帧数2～5，其余为有限正数。
# ***
def validate_material_settings(settings):
    if not isinstance(settings, dict) or set(settings) - set(DEFAULTS):
        raise ValueError('DISC_MATERIAL_FIELDS')
    values = dict(DEFAULTS, **settings)
    if type(values['stable_frames']) is not int or not 2 <= values['stable_frames'] <= 5:
        raise ValueError('DISC_MATERIAL_STABLE_FRAMES')
    for key, low, high in (('stability_px', 0.1, 100), ('angle_tolerance_deg', 0.1, 20),
                           ('minimum_edge_px', 1, 1000), ('maximum_frame_gap_s', 0.01, 2)):
        value = values[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
            raise ValueError('DISC_MATERIAL_RANGE:' + key)
    return values


class MaterialDiscFinder:
    # ***
    # 函数名字：__init__
    # 函数作用：创建仅处理最多三个中心坐标的圆盘推算器，不加载图像算法或设备。
    # 参数意义与范围：self：当前实例；settings：validate_material_settings支持的参数字典。
    # ***
    def __init__(self, settings):
        self.settings = validate_material_settings(settings)
        self.reset()

    # ***
    # 函数名字：reset
    # 函数作用：清除当前请求的稳定窗口与候选状态，避免跨请求沿用旧观测。
    # 参数意义与范围：self：当前实例。
    # ***
    def reset(self):
        self.anchor = None
        self.frames = 0
        self.last_timestamp = None
        self.edge = None
        self.state = 'searching'

    # ***
    # 函数名字：find
    # 函数作用：三个物块直接求重心；两个按倒三角边推算并等待2～5帧稳定；其它数量无结果。
    # 参数意义与范围：self：当前实例；detections：同帧过滤后的Detection序列；source_size：YOLO处理图正整数宽高；size：偏差输出图正整数宽高；timestamp：当前帧read开始的有限非负单调秒数。
    # ***
    def find(self, detections, source_size, size, timestamp):
        if (len(source_size) != 2 or len(size) != 2
                or any(type(v) is not int or v <= 0 for v in (*source_size, *size))
                or not math.isfinite(timestamp) or timestamp < 0):
            raise ValueError('DISC_MATERIAL_INPUT')
        marks = [d for d in detections if d.label in BLOCK_CODES and d.area > 0]
        points = tuple(((d.x1+d.x2)*0.5*size[0]/source_size[0],
                        (d.y1+d.y2)*0.5*size[1]/source_size[1]) for d in marks)
        if len(points) not in (2, 3) or not all(math.isfinite(v) for p in points for v in p):
            self.reset()
            self.state = 'insufficient_materials' if len(points) < 2 else 'ambiguous_materials'
            return None
        if len(points) == 3:
            self.reset()
            a, b, c = points
            cross = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if abs(cross) < self.settings['minimum_edge_px']**2 * 0.1:
                self.state = 'degenerate_triangle'
                return None
            center = tuple(sum(p[i] for p in points)/3 for i in (0, 1))
            vertices = points
            method = 'three_materials'
        else:
            a, b = sorted(points)
            dx, dy = b[0]-a[0], b[1]-a[1]
            angle = math.degrees(math.atan2(dy, dx))
            edge = min((0, -60, 60), key=lambda value: abs(angle-value))
            if math.hypot(dx, dy) < self.settings['minimum_edge_px'] or abs(angle-edge) > self.settings['angle_tolerance_deg']:
                self.reset()
                self.state = 'waiting_stop'
                return None
            # 上边的缺失顶点在下方；两条斜边的缺失顶点分别在右上方或左上方。
            nx, ny = (-dy, dx) if edge == 0 else (dy, -dx)
            midpoint = ((a[0]+b[0])/2, (a[1]+b[1])/2)
            center = (midpoint[0]+nx/(2*math.sqrt(3)), midpoint[1]+ny/(2*math.sqrt(3)))
            missing = (midpoint[0]+nx*math.sqrt(3)/2, midpoint[1]+ny*math.sqrt(3)/2)
            vertices = (a, b, missing)
            gap_ok = self.last_timestamp is not None and 0 < timestamp-self.last_timestamp <= self.settings['maximum_frame_gap_s']
            stable = self.anchor is not None and self.edge == edge and gap_ok and any(
                all(math.dist(p, q) <= self.settings['stability_px'] for p, q in zip(order, self.anchor))
                for order in permutations(points))
            if not stable:
                self.anchor, self.frames = points, 1
            else:
                self.frames += 1
            self.edge, self.last_timestamp = edge, timestamp
            if self.frames < self.settings['stable_frames']:
                self.state = 'waiting_stop'
                return None
            method = 'two_materials'
        self.state = 'measured'
        return dict(center=list(center), offset=[center[0]-size[0]/2, center[1]-size[1]/2],
                    vertices=[list(p) for p in vertices], observed=[list(p) for p in points],
                    method=method, stable_frames=self.frames if len(points) == 2 else 1)
