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
    args = parser.parse_args()
    assets = Path(__file__).resolve().parent / 'cad' / 'logistics_car' / 'gazebo'
    config = json.loads((assets / 'model.json').read_text(encoding='utf-8'))
    local = np.asarray(config['sensor_position_body_m'])
    subprocess.run([sys.executable, str(Path(__file__).with_name('create_lidar_world.py')),
                    '--world', str(args.world), '--output', str(args.output),
                    '--x', str(args.x), '--y', str(args.y), '--height', str(local[2]),
                    '--yaw-deg', str(args.yaw_deg)], check=True)
    tree = ET.parse(args.output)
    world = tree.getroot().find('world')
    lidar = world.find("model[@name='test_lidar']/link/sensor/lidar")
    # The GUI sees the housing; its own lidar ignores only the opaque housing, not the vehicle.
    ET.SubElement(lidar, 'visibility_mask').text = '1'
    yaw = math.radians(args.yaw_deg)
    bx = args.x - math.cos(yaw) * local[0] + math.sin(yaw) * local[1]
    by = args.y - math.sin(yaw) * local[0] - math.cos(yaw) * local[1]
    model = ET.SubElement(world, 'model', name='logistics_car')
    ET.SubElement(model, 'static').text = 'true'
    ET.SubElement(model, 'pose').text = f'{bx} {by} 0 0 0 {yaw}'
    link = ET.SubElement(model, 'link', name='body')
    if args.geometry == 'simple':
        parts = simple_parts(config)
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
        config['state'] = 'static_approximate_body_no_motion_or_gyro_data'
        config['body_geometry_status'] = 'approximate_shape_and_self_occlusion_not_exact_CAD'
        gyro = next(part for part in parts if part['name'] == 'gyro_placeholder')
        config['gyro_mount_reference'] = {'position_body_m': gyro['center'],
            'status': 'CAD_housing_center_only_model_axes_and_output_pending_user_details'}
    else:
        native_assets = args.output.parent / 'logistics_car_assets'
        shutil.copytree(assets, native_assets, dirs_exist_ok=True)
        mesh_visual(link, 'vehicle', native_assets / 'body.stl', 1, '0.55 0.60 0.65 1')
        mesh_visual(link, 'own_radar_housing', native_assets / 'radar.stl', 2, '0.12 0.12 0.12 1')
        segments = np.load(assets / 'scan_plane_segments.npy')
        config['geometry'] = 'detailed_CAD'
    gui = world.find('gui')
    if gui is not None:
        scene = next((plugin for plugin in gui.findall('plugin') if 'MinimalScene' in plugin.get('filename', '')), None)
        if scene is not None:
            pose = scene.find('camera_pose')
            if pose is None:
                pose = ET.SubElement(scene, 'camera_pose')
            pose.text = '1.0 0.35 0.65 0 0.48 2.30'
    ET.indent(tree)
    tree.write(args.output, encoding='utf-8', xml_declaration=True)
    truth_path = args.output.with_suffix('.truth.json')
    truth = json.loads(truth_path.read_text())
    truth['car_model'] = config
    truth['car_model']['world_body_pose_m_rad'] = [bx, by, 0, 0, 0, yaw]
    truth['car_model']['expected_self_ranges_m'] = self_ranges(
        segments, local, truth['sensor_profile']['samples'],
        truth['sensor_profile']['range_m'][0])
    truth['sensor_profile']['pose_status'] = config['sensor_pose_status']
    truth['status'] = f'{args.geometry}_geometry_CAD_mount_optical_datum_and_zero_unmeasured'
    truth_path.write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
