# Purpose: ground QR boards and exclude lower flat field/station visuals from the horizontal lidar plane while preserving upstream assets.
import argparse
import copy
import math
from pathlib import Path
import xml.etree.ElementTree as ET


def planar_station_visibility(world, models, scan_height):
    """Copy flat field/station includes and hide visuals below scan_height from lidar bit 1, retaining GUI bit 2 and all collisions."""
    records = []
    for include in list(world.findall('include')):
        kind = include.findtext('uri', '').removeprefix('model://')
        if kind not in ('processing_station', 'competition_field'):
            continue
        model = copy.deepcopy(ET.parse(Path(models)/kind/'model.sdf').getroot().find('model'))
        pose = [float(v) for v in include.findtext('pose', '0 0 0 0 0 0').split()]
        if len(pose) != 6 or not all(math.isfinite(v) for v in pose) or abs(pose[3])+abs(pose[4]) > 1e-8:
            raise ValueError('Station visibility requires a finite upright include pose')
        for part in [model, *model.findall('link')]:
            if any(abs(float(v)) > 1e-8 for v in part.findtext('pose', '0 0 0 0 0 0').split()):
                raise ValueError('Station local frame changed; recheck scan-height visibility')
        hidden = []
        top = -math.inf
        for visual in model.findall('link/visual'):
            vp = [float(v) for v in visual.findtext('pose', '0 0 0 0 0 0').split()]
            geometry = visual.find('geometry')
            if geometry.find('box') is not None:
                if abs(vp[3])+abs(vp[4]) > 1e-8:
                    raise ValueError('Rotated station box requires a new height-bound calculation')
                upper = vp[2]+float(geometry.findtext('box/size').split()[2])/2
            elif geometry.find('plane') is not None:
                if abs(vp[3])+abs(vp[4]) > 1e-8 or geometry.findtext('plane/normal').split() != ['0', '0', '1']:
                    raise ValueError('Station marking must remain a horizontal plane')
                upper = vp[2]
            elif geometry.find('mesh') is not None:
                uri = geometry.findtext('mesh/uri')
                if abs(vp[3])+abs(vp[4]) > 1e-8 or not uri.startswith(f'model://{kind}/'):
                    raise ValueError('Station marking mesh/frame changed')
                # Generated rings are ASCII STL; inspect actual vertex heights rather than inventing thickness.
                mesh = Path(models)/uri.removeprefix('model://')
                heights = [float(line.split()[3]) for line in mesh.read_text().splitlines() if line.strip().startswith('vertex ')]
                if not heights:
                    raise ValueError('Station marking mesh has no readable vertices')
                upper = vp[2]+max(heights)
            else:
                raise ValueError('Unknown station geometry; cannot establish scan-height visibility')
            upper += pose[2]
            top = max(top, upper)
            if upper < scan_height-1e-6:
                flags = visual.find('visibility_flags')
                if flags is None:
                    flags = ET.SubElement(visual, 'visibility_flags')
                flags.text = '2'
                hidden.append(visual.get('name'))
        model.set('name', include.findtext('name', 'processing_station'))
        ET.SubElement(model, 'pose').text = ' '.join(map(str, pose))
        index = list(world).index(include)
        world.remove(include)
        world.insert(index, model)
        records.append(dict(name=model.get('name'), top_z_m=top, scan_height_m=scan_height,
                            lidar_excluded_visuals=hidden, collision_and_gui_preserved=True))
    return records


def ground_qr_boards(world, models):
    """Replace QR includes in world with grounded model copies from models; preserve XY/yaw and move all visuals/collisions together."""
    records = []
    for include in list(world.findall('include')):
        if include.findtext('uri') != 'model://qr_board':
            continue
        model = copy.deepcopy(ET.parse(Path(models) / 'qr_board/model.sdf').getroot().find('model'))
        box = model.find("link/visual[@name='board']/geometry/box/size")
        size = [float(v) for v in box.text.split()]
        pose = [float(v) for v in include.findtext('pose', '0 0 0 0 0 0').split()]
        if len(size) != 3 or len(pose) != 6 or not all(math.isfinite(v) for v in size + pose):
            raise ValueError('Invalid QR board geometry or pose')
        if abs(pose[3]) + abs(pose[4]) > 1e-8 or min(size) <= 0:
            raise ValueError('Grounding requires an upright QR board with positive dimensions')
        # This upstream model has identity link and board poses. Refuse future offset geometry rather than guess its bottom.
        for part in [model, model.find('link'), model.find("link/visual[@name='board']"), model.find('link/collision')]:
            offset = [float(v) for v in part.findtext('pose', '0 0 0 0 0 0').split()]
            if any(abs(v) > 1e-8 for v in offset):
                raise ValueError('QR model local geometry changed; recheck ground-contact transform')
        previous = pose[2]
        pose[2] = size[2] / 2
        model.set('name', include.findtext('name', 'task_board'))
        node = ET.SubElement(model, 'pose')
        node.text = ' '.join(str(v) for v in pose)
        index = list(world).index(include)
        world.remove(include)
        world.insert(index, model)
        records.append(dict(name=model.get('name'), center_m=pose[:3], size_m=size,
                            bottom_z_m=0.0, top_z_m=size[2], previous_center_z_m=previous))
    return records


def main():
    """Read --world/--output and optional --models; write a standalone world overlay without changing source assets."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--models', type=Path)
    args = parser.parse_args()
    tree = ET.parse(args.world)
    ground_qr_boards(tree.getroot().find('world'), args.models or args.world.parent.parent / 'models')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(tree)
    tree.write(args.output, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    main()
