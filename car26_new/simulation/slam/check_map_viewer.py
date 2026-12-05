# Purpose: bounded synthetic ROS-message/Tk display check; no simulator truth feeds the estimator and no control topic is published.
import json
import math
import os
from pathlib import Path
import tkinter as tk

import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid
from std_msgs.msg import String
from map_viewer import MapViewer


def pose(x, y, yaw, frame, stamp):
    """Create a synthetic PoseStamped with x/y meters, yaw radians, frame and integer stamp seconds."""
    message = PoseStamped()
    message.header.frame_id, message.header.stamp.sec = frame, stamp
    message.pose.position.x, message.pose.position.y = float(x), float(y)
    message.pose.orientation.z, message.pose.orientation.w = math.sin(yaw/2), math.cos(yaw/2)
    return message


def main():
    """Exercise both blue zones, fixed 25-cell display, pose pairing and confirmed/invalidation transitions; save synthetic-view evidence."""
    output = Path(os.environ['CAR26_VIEW_CHECK_OUTPUT'])
    output.mkdir(parents=True, exist_ok=True)
    rclpy.init()
    node = rclpy.create_node('synthetic_map_view_check')
    root = tk.Tk()
    results = []
    try:
        for zone, y in [(1, 2.25), (2, .15)]:
            config = output/f'blue{zone}.view.json'
            config.write_text(json.dumps({'start_zone': zone, 'initial_body_pose_m_rad': [2.245, y, math.pi]}))
            window = tk.Toplevel(root)
            viewer = MapViewer(window, node, output/f'blue{zone}', config)
            window.update()
            viewer.draw()
            assert len(viewer.canvas.find_withtag('cell_label')) == 25
            assert len(viewer.canvas.find_withtag('field_grid')) == 12
            grid = OccupancyGrid()
            grid.header.frame_id = 'slam_map'
            grid.info.width = grid.info.height = 160
            grid.info.resolution = .025
            grid.info.origin.position.x = grid.info.origin.position.y = -2.
            grid.info.origin.orientation.w = 1.
            grid.data = [-1]*25600
            # A synthetic local L shape makes the occupancy raster's 180-degree rotation visually inspectable.
            for row in range(70, 88):
                for col in range(80, 102):
                    grid.data[row*160+col] = 100 if row == 70 or col == 80 else 0
            viewer.receive_map(grid)
            viewer.receive_pose(pose(0, 0, 0, 'slam_map', 1))
            viewer.receive_pose(pose(.2, 0, .1, 'slam_map', 2))
            viewer.labels()
            viewer.draw()
            window.update()
            shown = viewer.field.to_field((.2, 0, .1))
            assert abs(shown[0]-2.045) < 1e-9 and abs(shown[1]-y) < 1e-9
            arrow = viewer.canvas.coords(viewer.canvas.find_withtag('body_heading')[0])
            assert arrow[2] < arrow[0]  # Local forward points west in the field, including the displayed heading.
            assert viewer.grid.info.resolution == .025
            viewer.save_evidence()
            # Render the actual Tk canvas export, avoiding dependence on WSL's desktop screenshot interface.
            from PIL import Image
            with Image.open(output/f'blue{zone}'/'canvas.ps') as image:
                image.load()
                image.save(output/f'blue{zone}.png')
            viewer.receive_status(String(data='{"field_initialized":true}'))
            viewer.receive_field(pose(1, 1, .6, 'race_map', 99))
            assert viewer.field.confirmed is None  # Mismatched time must never be used for alignment.
            viewer.receive_field(pose(1, 1, .6, 'race_map', 2))
            assert viewer.field.confirmed is not None
            actual = viewer.field.to_field((.2, 0, .1))
            assert max(abs(a-b) for a, b in zip(actual, (1, 1, .6))) < 1e-9
            viewer.receive_status(String(data='{"field_initialized":false}'))
            assert viewer.field.confirmed is None and viewer.field_pose is None
            viewer.zoom = 2.
            viewer.offset = [35., -28.]
            viewer.draw()
            assert len(viewer.canvas.find_withtag('cell_label')) == 25
            viewer.fit()
            viewer.draw()
            results.append({'zone': zone, 'passed': True, 'display_pose_m_rad': shown, 'cells': 25})
            window.destroy()
        (output/'result.json').write_text(json.dumps({'passed': True, 'input': 'synthetic_messages_not_live_SLAM_accuracy',
                         'cases': results}, ensure_ascii=False, indent=2), encoding='utf-8')
    finally:
        node.destroy_node()
        rclpy.shutdown()
        root.destroy()


if __name__ == '__main__':
    main()
