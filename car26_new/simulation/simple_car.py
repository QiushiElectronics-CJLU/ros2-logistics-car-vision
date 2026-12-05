# Purpose: describe a mesh-free car and independently intersect its approximate body with the lidar plane.
import math
import xml.etree.ElementTree as ET

import numpy as np


def simple_parts(config, folded=False):
    """Return approximate parts in meters using config's CAD frame; folded shortens the diagnostic arm to fit departure."""
    ground_cad_y = config['cad_origin_m'][1]
    axle_height = -0.0017602879564667107 - ground_cad_y
    lower_z = 0.03423971204353328 - ground_cad_y
    upper_z = 0.08073971204353328 - ground_cad_y
    parts = []
    for x, front in [(0.105, 'front'), (-0.105, 'rear')]:
        for y, side in [(0.105, 'left'), (-0.105, 'right')]:
            parts.append(dict(name=f'wheel_{front}_{side}', shape='cylinder_y',
                              center=[x, y, axle_height], radius=axle_height,
                              length=0.051, color='0.10 0.11 0.13 1', flags=1))
    for name, center, size, color in [
        ('lower_plate', [0, 0, lower_z], [0.28, 0.26, 0.008], '0.25 0.43 0.60 1'),
        ('upper_plate', [0, 0, upper_z], [0.28, 0.26, 0.005], '0.38 0.56 0.72 1'),
        ('left_post', [0, 0.118, (lower_z + upper_z) / 2], [0.012, 0.012, upper_z - lower_z], '0.6 0.6 0.6 1'),
        ('right_post', [0, -0.118, (lower_z + upper_z) / 2], [0.012, 0.012, upper_z - lower_z], '0.6 0.6 0.6 1'),
        ('mast_left', [-0.14, 0.010, 0.23], [0.020, 0.020, 0.30], '0.65 0.65 0.68 1'),
        ('mast_right', [-0.078, 0.042, 0.23], [0.020, 0.020, 0.30], '0.65 0.65 0.68 1'),
        ('arm', [-0.10, 0.02, 0.304], [0.38, 0.024, 0.020], '0.85 0.60 0.15 1'),
        ('gripper_mount', [0.035, 0.060, 0.255], [0.035, 0.065, 0.09], '0.85 0.60 0.15 1'),
        ('gripper_left', [0.060, 0.095, 0.195], [0.070, 0.012, 0.05], '0.80 0.45 0.12 1'),
        ('gripper_right', [0.060, 0.040, 0.195], [0.070, 0.012, 0.05], '0.80 0.45 0.12 1'),
        ('gyro_placeholder', [-0.024, 0, 0.02123971204353328 - ground_cad_y],
         [0.057, 0.045, 0.018], '0.15 0.65 0.30 1'),
    ]:
        parts.append(dict(name=name, shape='box', center=center, size=size, color=color, flags=1))
    sensor = config['sensor_position_body_m']
    parts.append(dict(name='own_radar_housing', shape='cylinder_z',
                      center=[sensor[0], sensor[1], sensor[2] + 0.0105], radius=0.028,
                      length=0.041, color='0.12 0.12 0.12 1', flags=2))
    if folded:
        arm = next(part for part in parts if part['name'] == 'arm')
        arm['center'] = [-0.035, 0.02, 0.304]
        arm['size'] = [0.21, 0.024, 0.020]
    return parts


def add_visuals(link, parts):
    """Add parts as SDF primitive visuals to link, with own radar housing excluded from lidar visibility."""
    for part in parts:
        visual = ET.SubElement(link, 'visual', name=part['name'])
        roll = math.pi / 2 if part['shape'] == 'cylinder_y' else 0
        ET.SubElement(visual, 'pose').text = ' '.join(map(str, [*part['center'], roll, 0, 0]))
        ET.SubElement(visual, 'visibility_flags').text = str(part['flags'])
        geometry = ET.SubElement(visual, 'geometry')
        if part['shape'] == 'box':
            ET.SubElement(ET.SubElement(geometry, 'box'), 'size').text = ' '.join(map(str, part['size']))
        else:
            cylinder = ET.SubElement(geometry, 'cylinder')
            for key in ['radius', 'length']:
                ET.SubElement(cylinder, key).text = str(part[key])
        material = ET.SubElement(visual, 'material')
        for key in ['ambient', 'diffuse']:
            ET.SubElement(material, key).text = part['color']


def part_bounds(parts):
    """Return the combined body-frame bounds of boxes and cylinders in parts, including the radar housing."""
    corners = []
    for part in parts:
        if part['shape'] == 'box':
            half = np.asarray(part['size']) / 2
        elif part['shape'] == 'cylinder_y':
            half = np.array([part['radius'], part['length'] / 2, part['radius']])
        else:
            half = np.array([part['radius'], part['radius'], part['length'] / 2])
        corners.extend([np.asarray(part['center']) - half, np.asarray(part['center']) + half])
    return [np.min(corners, axis=0).tolist(), np.max(corners, axis=0).tolist()]


def scan_segments(parts, height):
    """Intersect axis-aligned boxes and transverse wheel cylinders in parts with horizontal height, excluding radar housing."""
    segments = []
    for part in parts:
        if part['flags'] != 1:
            continue
        x, y, z = part['center']
        if part['shape'] == 'box':
            sx, sy, sz = part['size']
            if abs(height - z) > sz / 2:
                continue
            hx, hy = sx / 2, sy / 2
        elif part['shape'] == 'cylinder_y':
            squared = part['radius'] ** 2 - (height - z) ** 2
            if squared <= 0:
                continue
            hx, hy = math.sqrt(squared), part['length'] / 2
        else:
            raise ValueError(f'Unsupported scan-visible primitive: {part["shape"]}')
        corners = [[x - hx, y - hy], [x + hx, y - hy], [x + hx, y + hy], [x - hx, y + hy]]
        segments.extend([[corners[index], corners[(index + 1) % 4]] for index in range(4)])
    return np.asarray(segments).reshape(-1, 2, 2)
