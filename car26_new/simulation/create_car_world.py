# Purpose: add a mesh-free car by default, retaining the CAD-derived provisional C1 placement and optional detailed geometry.
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import numpy as np
from simple_car import add_visuals, part_bounds, scan_segments, simple_parts


def self_ranges(segments, sensor, count, minimum):
    """Intersect body-frame segments with count ROS rays from sensor, ignoring hits closer than minimum meters."""
    start = segments[:, 0] - sensor[:2]
    edge = segments[:, 1] - segments[:, 0]
    numerator = start[:, 0] * edge[:, 1] - start[:, 1] * edge[:, 0]
    result = []
    for index in range(count):
        angle = -math.pi + index * 2 * math.pi / count
        dx, dy = math.cos(angle), math.sin(angle)
        denominator = dx * edge[:, 1] - dy * edge[:, 0]
        safe = np.where(np.abs(denominator) > 1e-12, denominator, np.nan)
        distance = numerator / safe
        position = (start[:, 0] * dy - start[:, 1] * dx) / safe
        valid = distance[(distance >= minimum) & (position >= 0) & (position <= 1)]
        result.append(float(valid.min()) if len(valid) else None)
    return result


def mesh_visual(link, name, mesh_path, flags, color):
    """Add a visual to link using mesh_path, visibility flags and RGBA color."""
    visual = ET.SubElement(link, 'visual', name=name)
    ET.SubElement(visual, 'visibility_flags').text = str(flags)
    mesh = ET.SubElement(ET.SubElement(visual, 'geometry'), 'mesh')
    ET.SubElement(mesh, 'uri').text = mesh_path.resolve().as_uri()
    material = ET.SubElement(visual, 'material')
    ET.SubElement(material, 'ambient').text = color
    ET.SubElement(material, 'diffuse').text = color


def main():
    """Read world/output, geometry selection and sensor pose; add static car geometry and independent occlusion truth."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--x', type=float, default=0.3)
    parser.add_argument('--y', type=float, default=1.2)
    parser.add_argument('--yaw-deg', type=float, default=0)
    parser.add_argument('--geometry', choices=['simple', 'cad'], default='simple')
    parser.add_argument('--body-occlusion', choices=['model', 'wheels', 'disabled'], default='model',
                        help='model retains all body shadows; wheels restores only wheel returns; disabled is a transparent-body comparison')
    parser.add_argument('--start-zone', type=int, choices=[1, 2], help='Folded car in the selected blue zone; overrides fixture X/Y/yaw')
    args = parser.parse_args()
    if args.body_occlusion == 'wheels' and args.geometry != 'simple':
        parser.error('Wheel-only visibility requires simplified geometry; use model or disabled for detailed CAD')
    assets = Path(__file__).resolve().parent / 'cad' / 'logistics_car' / 'gazebo'
    config = json.loads((assets / 'model.json').read_text(encoding='utf-8'))
    local = np.asarray(config['sensor_position_body_m'])
    rules = json.loads(Path(__file__).with_name('motion_rules.json').read_text(encoding='utf-8'))
    if args.start_zone:
        zone = next(zone for zone in rules['blue_zones'] if zone['id'] == f'start_{args.start_zone}')
        if args.geometry != 'simple':
            parser.error('Blue-zone departure requires the simplified folded model; detailed CAD is unfolded')
        parts = simple_parts(config, folded=True)
        bounds = np.asarray(part_bounds(parts))
        if np.any(bounds[1, :2] - bounds[0, :2] > np.asarray(zone['size_m'])) or bounds[1, 2] > rules['mission']['initial_max_height_m']:
            parser.error('Folded departure projection exceeds the blue-zone envelope')
        # West-facing heading is a repeatable simulator preset, not a measured initial yaw.
        args.yaw_deg = 180.0
        center = (bounds[0, :2] + bounds[1, :2]) / 2
        body = np.asarray(zone['center_m']) + center
        args.x, args.y = (body - local[:2]).tolist()
    subprocess.run([sys.executable, str(Path(__file__).with_name('create_lidar_world.py')),
                    '--world', str(args.world), '--output', str(args.output),
                    '--x', str(args.x), '--y', str(args.y), '--height', str(local[2]),
                    '--yaw-deg', str(args.yaw_deg)], check=True)
    tree = ET.parse(args.output)
    world = tree.getroot().find('world')
    lidar = world.find("model[@name='test_lidar']/link/sensor/lidar")
    # The GUI sees the housing; its own lidar ignores only the opaque housing, not the vehicle.
    lidar.find('visibility_mask').text = '1'
    yaw = math.radians(args.yaw_deg)
    bx = args.x - math.cos(yaw) * local[0] + math.sin(yaw) * local[1]
    by = args.y - math.sin(yaw) * local[0] - math.cos(yaw) * local[1]
    model = ET.SubElement(world, 'model', name='logistics_car')
    ET.SubElement(model, 'static').text = 'true'
    ET.SubElement(model, 'pose').text = f'{bx} {by} 0 0 0 {yaw}'
    link = ET.SubElement(model, 'link', name='body')
    # Gazebo's simulated IMU is reduced to the two real Z channels by gyro_adapter.py.
    # Zero noise is a baseline, not a claim about physical HWT101 drift or accuracy.
    ET.SubElement(world, 'plugin', filename='gz-sim-imu-system', name='gz::sim::systems::Imu')
    gyro_sensor = ET.SubElement(link, 'sensor', name='single_axis_gyro_source', type='imu')
    ET.SubElement(gyro_sensor, 'always_on').text = 'true'
    ET.SubElement(gyro_sensor, 'update_rate').text = '100'
    ET.SubElement(gyro_sensor, 'topic').text = '/simulation/gyro/raw'
    ET.SubElement(gyro_sensor, 'gz_frame_id').text = 'base_link'
    ET.SubElement(gyro_sensor, 'imu')
    if args.geometry == 'simple':
        parts = simple_parts(config, folded=bool(args.start_zone))
        if args.body_occlusion == 'wheels':
            for part in parts:
                part['flags'] = 1 if part['name'].startswith('wheel_') else 2
        add_visuals(link, parts)
        segments = scan_segments(parts, local[2])
        config['reference_cad_body_triangles'] = config.pop('body_triangles')
        for key in ['native_triangles', 'mesh_grid_m', 'mesh_vertex_shift_bound_m', 'body_bounds_m']:
            config['reference_cad_' + key] = config.pop(key)
        config['body_triangles'] = 0
        config['body_bounds_m'] = part_bounds(parts)
        config['geometry'] = 'simple_primitives'
        config['primitive_count'] = len(parts)
        config['parts'] = parts
        config['scan_plane_segments'] = len(segments)
        config['state'] = 'static_approximate_body_100Hz_simulated_gyro_source_no_drive'
        config['body_geometry_status'] = 'approximate_shape_and_self_occlusion_not_exact_CAD'
        gyro = next(part for part in parts if part['name'] == 'gyro_placeholder')
        config['gyro_mount_reference'] = {'position_body_m': gyro['center'],
            'model': 'HWT101', 'output_rate_hz': 100,
            'status': 'CAD_housing_center_only_axes_and_zero_pending'}
    else:
        native_assets = args.output.parent / 'logistics_car_assets'
        shutil.copytree(assets, native_assets, dirs_exist_ok=True)
        mesh_visual(link, 'vehicle', native_assets / 'body.stl', 1, '0.55 0.60 0.65 1')
        mesh_visual(link, 'own_radar_housing', native_assets / 'radar.stl', 2, '0.12 0.12 0.12 1')
        segments = np.load(assets / 'scan_plane_segments.npy')
        config['geometry'] = 'detailed_CAD'
    config['self_occlusion_mode'] = args.body_occlusion
    if args.body_occlusion == 'disabled':
        for visual in link.findall('visual'):
            visual.find('visibility_flags').text = '2'
        for part in config.get('parts', []):
            part['flags'] = 2
        segments = np.empty((0, 2, 2))
    config['scan_plane_segments'] = len(segments)
    gui = world.find('gui')
    if gui is not None:
        scene = next((plugin for plugin in gui.findall('plugin') if 'MinimalScene' in plugin.get('filename', '')), None)
        if scene is not None:
            pose = scene.find('camera_pose')
            if pose is None:
                pose = ET.SubElement(scene, 'camera_pose')
            pose.text = ('1.5 1.5 0.8 0 0.58 0.7854' if args.start_zone == 1 else
                         '1.5 0.9 0.8 0 0.58 -0.7854' if args.start_zone == 2 else
                         '1.0 0.35 0.65 0 0.48 2.30')
    ET.indent(tree)
    tree.write(args.output, encoding='utf-8', xml_declaration=True)
    truth_path = args.output.with_suffix('.truth.json')
    truth = json.loads(truth_path.read_text())
    truth['car_model'] = config
    truth['car_model']['world_body_pose_m_rad'] = [bx, by, 0, 0, 0, yaw]
    truth['car_model']['expected_self_ranges_m'] = self_ranges(
        segments, local, truth['sensor_profile']['samples'],
        truth['sensor_profile']['range_m'][0])
    truth['car_model']['departure_preset'] = {'zone': args.start_zone,
        'posture': 'simplified_folded' if args.start_zone else 'extended_fixture',
        'heading_status': 'west_facing_simulation_preset_not_localization_result',
        'pose_is_evaluation_truth_only': True}
    # Robot calibration is allowed input to SLAM; deliberately exclude the actual world pose and obstacles.
    robot = {'sensor_position_body_m': local.tolist(),
             'samples': truth['sensor_profile']['samples'],
             'self_ranges_m': truth['car_model']['expected_self_ranges_m']}
    args.output.with_suffix('.robot.json').write_text(json.dumps(robot, indent=2), encoding='utf-8')
    # Separate display-only preset: never add this pose or the field layout to the estimator's robot calibration.
    view = {'purpose': 'display_only_simulation_start_alignment_not_localization_input',
            'field_size_m': rules['map_frame']['field_size_m'], 'blue_zones': rules['blue_zones'],
            'start_zone': args.start_zone,
            'initial_body_pose_m_rad': [bx, by, yaw] if args.start_zone else None}
    args.output.with_suffix('.view.json').write_text(json.dumps(view, ensure_ascii=False, indent=2), encoding='utf-8')
    truth['sensor_profile']['pose_status'] = config['sensor_pose_status']
    truth['status'] = f'{args.geometry}_geometry_CAD_mount_optical_datum_and_zero_unmeasured'
    truth_path.write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
