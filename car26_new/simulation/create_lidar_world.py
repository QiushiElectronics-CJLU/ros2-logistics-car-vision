# Purpose: add a fixed test lidar to an upstream field without editing its resources.
import argparse
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
from c1_profile import SYSTEM_CONFIG, load_profile
from field_geometry import ground_qr_boards, planar_station_visibility


def main():
    """Read CLI paths and a test sensor pose; write an isolated world and truth file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--x', type=float, default=0.3)
    parser.add_argument('--y', type=float, default=1.2)
    parser.add_argument('--height', type=float, default=0.05)
    parser.add_argument('--yaw-deg', type=float, default=0.0)
    parser.add_argument('--noise-stddev', type=float, default=0.0)
    parser.add_argument('--system-config', type=Path, default=SYSTEM_CONFIG)
    args = parser.parse_args()
    values = (args.x, args.y, args.height, args.yaw_deg, args.noise_stddev)
    if not all(math.isfinite(value) for value in values):
        parser.error('Pose and noise values must be finite')
    if args.height <= 0 or args.noise_stddev < 0:
        parser.error('Height must be positive; noise must be nonnegative')
    profile = load_profile(args.system_config)
    profile['noise_stddev_m'] = args.noise_stddev
    root = ET.parse(args.world)
    world = root.getroot().find('world')
    if world is None:
        parser.error('Input must contain a world')
    qr_boards = ground_qr_boards(world, args.world.parent.parent / 'models')
    stations = planar_station_visibility(world, args.world.parent.parent / 'models', args.height)
    yaw = math.radians(args.yaw_deg)
    plugin = ET.SubElement(world, 'plugin', filename='gz-sim-sensors-system',
                           name='gz::sim::systems::Sensors')
    ET.SubElement(plugin, 'render_engine').text = 'ogre2'
    model = ET.SubElement(world, 'model', name='test_lidar')
    ET.SubElement(model, 'static').text = 'true'
    ET.SubElement(model, 'pose').text = f'{args.x} {args.y} {args.height} 0 0 {yaw}'
    link = ET.SubElement(model, 'link', name='lidar_link')
    sensor = ET.SubElement(link, 'sensor', name='scan', type='gpu_lidar')
    ET.SubElement(sensor, 'always_on').text = 'true'
    ET.SubElement(sensor, 'update_rate').text = str(profile['rate_hz'])
    ET.SubElement(sensor, 'topic').text = '/simulation/lidar/scan'
    ET.SubElement(sensor, 'gz_frame_id').text = 'lidar_link'
    lidar = ET.SubElement(sensor, 'lidar')
    ET.SubElement(lidar, 'visibility_mask').text = '1'
    horizontal = ET.SubElement(ET.SubElement(lidar, 'scan'), 'horizontal')
    # Avoid duplicating the -180/+180 degree ray in a full revolution.
    for key, value in [('samples', profile['samples']), ('resolution', 1),
                       ('min_angle', -math.pi),
                       ('max_angle', math.pi - profile['angle_increment_rad'])]:
        ET.SubElement(horizontal, key).text = str(value)
    vertical = ET.SubElement(lidar.find('scan'), 'vertical')
    for key, value in [('samples', 1), ('resolution', 1), ('min_angle', 0), ('max_angle', 0)]:
        ET.SubElement(vertical, key).text = str(value)
    ranges = ET.SubElement(lidar, 'range')
    for key, value in [('min', profile['range_m'][0]), ('max', profile['range_m'][1]),
                       ('resolution', profile['range_resolution_m'])]:
        ET.SubElement(ranges, key).text = str(value)
    if args.noise_stddev:
        noise = ET.SubElement(lidar, 'noise', type='gaussian')
        ET.SubElement(noise, 'mean').text = '0'
        ET.SubElement(noise, 'stddev').text = str(args.noise_stddev)
    obstacles = []
    for include in world.findall('include'):
        if include.findtext('uri') == 'model://cylinder_obstacle':
            pose = [float(value) for value in include.findtext('pose', '0 0 0 0 0 0').split()]
            obstacles.append({'name': include.findtext('name'), 'position_m': pose[:3]})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root)
    root.write(args.output, encoding='utf-8', xml_declaration=True)
    truth = {'source_world': str(args.world), 'sensor_pose_m_rad':
             [args.x, args.y, args.height, 0, 0, yaw], 'obstacles': obstacles,
             'sensor_profile': profile, 'qr_boards': qr_boards, 'planar_scan_geometry': stations,
             'status': 'C1_spec_aligned_pose_pending_user_model'}
    args.output.with_suffix('.truth.json').write_text(
        json.dumps(truth, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
