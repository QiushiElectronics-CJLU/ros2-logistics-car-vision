# Purpose: independently audit real simulated scans against saved scene geometry; evaluation truth never enters the SLAM estimator.
import argparse
import json
import math
from pathlib import Path
import time

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import OccupancyGrid


def self_return_count(scan, truth):
    """Count actual returns within 15mm of independently generated body/wheel ray distances for the same scan indices."""
    predicted = truth['car_model']['expected_self_ranges_m']
    return sum(p is not None and math.isfinite(r) and abs(r-p) < .015 for p, r in zip(predicted, scan.ranges))


def unblocked_obstacle_beams(truth):
    """Predict unblocked cylinder beams by analytic circle intersections and the generated body ray mask; use only for evaluation."""
    sx, sy, _, _, _, yaw = truth['sensor_pose_m_rad']
    count = truth['sensor_profile']['samples']
    mask = truth['car_model']['expected_self_ranges_m']
    visible = {item['name']: 0 for item in truth['obstacles']}
    for index in range(count):
        angle = -math.pi+index*2*math.pi/count+yaw
        dx, dy = math.cos(angle), math.sin(angle)
        for item in truth['obstacles']:
            x, y, _ = item['position_m']
            vx, vy = x-sx, y-sy
            along = vx*dx+vy*dy
            discriminant = .025**2-(vx*vx+vy*vy-along*along)
            if along > 0 and discriminant >= 0:
                entry = along-math.sqrt(discriminant)
                if mask[index] is None or mask[index] >= entry:
                    visible[item['name']] += 1
    return visible


def object_return_counts(scan, truth):
    """Count measured endpoints near two obstacle surfaces and station rectangles using independent evaluation truth, never modifying scan."""
    sx, sy, _, _, _, yaw = truth['sensor_pose_m_rad']
    obstacles = {item['name']: 0 for item in truth['obstacles']}
    stations = {'coarse': 0, 'temporary': 0}
    for index, distance in enumerate(scan.ranges):
        if not math.isfinite(distance):
            continue
        angle = scan.angle_min+index*scan.angle_increment+yaw
        x, y = sx+distance*math.cos(angle), sy+distance*math.sin(angle)
        for item in truth['obstacles']:
            ox, oy, _ = item['position_m']
            if abs(math.hypot(x-ox, y-oy)-.025) < .02:
                obstacles[item['name']] += 1
        if .89 <= x <= 1.51 and -.02 <= y <= .17:
            stations['coarse'] += 1
        if -.02 <= x <= .17 and .89 <= y <= 1.51:
            stations['temporary'] += 1
    return {'obstacles': obstacles, 'stations': stations}


def main():
    """Read --truth and --output; observe the running simulation for five seconds and count actual returns near field objects."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--truth', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--require-visibility', action='store_true', help='Require two obstacle returns/map clusters and no station-region returns')
    args = parser.parse_args()
    truth = json.loads(args.truth.read_text())
    sx, sy, height, _, _, yaw = truth['sensor_pose_m_rad']
    samples = {}
    rclpy.init()
    node = rclpy.create_node('field_scan_geometry_audit')
    subscriptions = []
    maps = []
    subscriptions.append(node.create_subscription(OccupancyGrid, '/map', maps.append, 10))
    for topic in ('/scan_raw', '/scan', '/slam/scan'):
        subscriptions.append(node.create_subscription(LaserScan, topic, lambda m, name=topic: samples.update({name: m}), qos_profile_sensor_data))
    try:
        deadline = time.monotonic()+5
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
        result = {'sensor_height_m': height, 'topics': {}}
        if maps:
            grid = maps[-1]
            bx, by, _, _, _, heading = truth['car_model']['world_body_pose_m_rad']
            occupied = {item['name']: 0 for item in truth['obstacles']}
            for index, value in enumerate(grid.data):
                if value < 50:
                    continue
                x = grid.info.origin.position.x+(index % grid.info.width+.5)*grid.info.resolution
                y = grid.info.origin.position.y+(index // grid.info.width+.5)*grid.info.resolution
                fx, fy = bx+math.cos(heading)*x-math.sin(heading)*y, by+math.sin(heading)*x+math.cos(heading)*y
                for item in truth['obstacles']:
                    ox, oy, _ = item['position_m']
                    if math.hypot(fx-ox, fy-oy) < .08:
                        occupied[item['name']] += 1
            result['map_obstacle_occupied_cells'] = occupied
            result['map_resolution_m'] = grid.info.resolution
        for topic, scan in samples.items():
            hits = {item['name']: [] for item in truth['obstacles']}
            pads = {'coarse': [], 'temporary': []}
            expected, blocked = {}, {}
            self_ranges = truth['car_model']['expected_self_ranges_m']
            for i, distance in enumerate(scan.ranges):
                angle = scan.angle_min+i*scan.angle_increment+yaw
                dx, dy = math.cos(angle), math.sin(angle)
                if math.isfinite(distance):
                    x, y = sx+distance*dx, sy+distance*dy
                    for item in truth['obstacles']:
                        ox, oy, _ = item['position_m']
                        if abs(math.hypot(x-ox, y-oy)-.025) < .02:
                            hits[item['name']].append([i, distance, x, y])
                    if .89 <= x <= 1.51 and -.02 <= y <= .17:
                        pads['coarse'].append([i, distance, x, y])
                    if -.02 <= x <= .17 and .89 <= y <= 1.51:
                        pads['temporary'].append([i, distance, x, y])
                for item in truth['obstacles']:
                    name = item['name']
                    ox, oy, _ = item['position_m']
                    vx, vy = ox-sx, oy-sy
                    along = vx*dx+vy*dy
                    discriminant = .025**2-(vx*vx+vy*vy-along*along)
                    if along > 0 and discriminant >= 0:
                        entry = along-math.sqrt(discriminant)
                        expected[name] = expected.get(name, 0)+1
                        if self_ranges[i] is not None and self_ranges[i] < entry:
                            blocked[name] = blocked.get(name, 0)+1
            result['topics'][topic] = {'obstacle_hits': hits, 'station_hits': pads,
                'expected_obstacle_beams_without_occlusion': expected, 'body_blocked_beams': blocked,
                'finite_returns': sum(math.isfinite(v) for v in scan.ranges),
                'matched_self_returns': self_return_count(scan, truth)}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        if args.require_visibility:
            assert '/slam/scan' in result['topics'], 'No SLAM input scan'
            item = result['topics']['/slam/scan']
            assert all(len(v) >= 2 for v in item['obstacle_hits'].values()), 'Missing obstacle returns'
            assert not any(item['station_hits'].values()), 'Unexpected station-region returns'
            assert all(v > 0 for v in result.get('map_obstacle_occupied_cells', {}).values()) and maps, 'Missing map evidence'
        print(json.dumps({'sensor_height_m': height, 'topics': {name: {
            'obstacles': {k: len(v) for k, v in item['obstacle_hits'].items()},
            'stations': {k: len(v) for k, v in item['station_hits'].items()},
            'expected': item['expected_obstacle_beams_without_occlusion'], 'body_blocked': item['body_blocked_beams'],
            'matched_self_returns': item['matched_self_returns']}
            for name, item in result['topics'].items()}, 'map_obstacle_occupied_cells': result.get('map_obstacle_occupied_cells')}, ensure_ascii=False))
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
