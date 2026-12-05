# Purpose: derive the simulated C1 profile from project settings and adapt scans to its parser.
import json
import math
from pathlib import Path
import sys


SYSTEM_CONFIG = Path(__file__).resolve().parents[1] / 'config' / 'system.json'
SPEC_URL = 'https://www.slamtec.com/cn/c1/spec'


def load_profile(config_path=SYSTEM_CONFIG):
    """Read config_path; combine configured scan limits with manufacturer C1 specifications."""
    radar = json.loads(Path(config_path).read_text(encoding='utf-8-sig'))['radar']
    rate = float(radar['frequency_hz'])
    lower, upper = float(radar['min_range_m']), float(radar['max_range_m'])
    if not math.isfinite(rate) or not 8 <= rate <= 12:
        raise ValueError('C1 scan frequency must be within 8 to 12 Hz')
    if not (0.05 <= lower < upper <= 12):
        raise ValueError('Configured C1 range must be within 0.05 to 12 m')
    samples = round(5000 / rate)
    return {
        'model': 'SLAMTEC RPLIDAR C1', 'scan_mode': 'Standard',
        'source': SPEC_URL, 'system_config': str(config_path),
        'baudrate': int(radar['baudrate']), 'rate_hz': rate,
        'sample_rate_hz': 5000, 'samples': samples,
        'angle_increment_rad': 2 * math.pi / samples,
        'range_m': [lower, upper], 'range_resolution_m': 0.015,
        'accuracy_bound_m': 0.03, 'black_target_max_range_m': 6,
        'protocol_distance_unit_m': 0.00025,
        'minimum_quality': int(radar['minimum_quality']),
        'cluster_gap_m': float(radar['cluster_gap_m']),
        'minimum_cluster_points': int(radar['minimum_cluster_points']),
        'extrinsic': radar['extrinsic'],
        'extrinsic_calibrated': bool(radar['extrinsic_calibrated']),
        'pose_status': 'test_pose_pending_user_model',
        'limitations': [
            'Ideal geometric returns; surface reflectivity is not modeled.',
            'Gaussian noise, if requested, is an assumption, not measured C1 noise.',
            'Frames are instantaneous; nominal point timing does not simulate motion distortion.',
            'Quality is synthetic; UART transport and motor control are not simulated.',
            'Samples per revolution are rounded from 5000 / configured scan frequency.',
        ],
    }


def standard_packet(ranges, angle_min, angle_increment, profile):
    """Convert ROS CCW ranges/angles into one clockwise C1 Standard revolution using profile limits."""
    points = []
    for index, distance in enumerate(ranges):
        angle = math.degrees(-(angle_min + index * angle_increment)) % 360
        valid = math.isfinite(distance) and profile['range_m'][0] <= distance <= profile['range_m'][1]
        # Standard encoding has Q6 angles and Q2 millimeter distances; quality is a test value.
        angle_q6 = round(angle * 64) % (360 * 64)
        distance_q2 = round(distance * 4000) if valid else 0
        points.append((angle_q6, distance_q2, 15 if valid else 0))
    points.sort(key=lambda point: point[0])
    packet = bytearray()
    for index, (angle, distance, quality) in enumerate(points):
        packet.extend(((quality << 2) | (1 if index == 0 else 2),
                       ((angle & 127) << 1) | 1, angle >> 7,
                       distance & 255, distance >> 8))
    return bytes(packet)


def evaluate_scan(ranges, angle_min, angle_increment, profile):
    """Pass ROS ranges/angles through the project's real Standard parser and clustering with profile."""
    source = str(Path(__file__).resolve().parents[1] / 'src' / 'car26_system')
    if source not in sys.path:
        sys.path.insert(0, source)
    from car26.radar.protocol import StandardParser
    from car26.radar.processing import cluster_points
    packet = standard_packet(ranges, angle_min, angle_increment, profile)
    parser = StandardParser()
    decoded = parser.feed(packet)
    points = [point for _, point in decoded
              if profile['range_m'][0] <= point.distance_m <= profile['range_m'][1]
              and point.quality >= profile['minimum_quality']]
    obstacles = cluster_points(points, profile['cluster_gap_m'], profile['minimum_cluster_points'])
    return {'protocol_nodes': len(decoded), 'protocol_dropped_bytes': parser.dropped_bytes,
            'valid_points': len(points), 'revolution_start_flags': sum(first for first, _ in decoded),
            'obstacles': [vars(obstacle) for obstacle in obstacles]}
