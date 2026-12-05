# Purpose: transform only the map display into field coordinates; never supply simulation presets to the SLAM estimator.
import json
import math
from pathlib import Path


def compose(a, b):
    """Compose planar poses a and b, each containing x/y meters and counterclockwise yaw radians."""
    c, s = math.cos(a[2]), math.sin(a[2])
    return (a[0] + c*b[0] - s*b[1], a[1] + s*b[0] + c*b[1],
            math.atan2(math.sin(a[2]+b[2]), math.cos(a[2]+b[2])))


def inverse(pose):
    """Invert planar pose containing x/y meters and yaw radians."""
    x, y, yaw = pose
    c, s = math.cos(yaw), math.sin(yaw)
    return (-c*x-s*y, s*x-c*y, -yaw)


def image_affine(alignment, origin, resolution, rows, left, bottom, ppm):
    """Return PIL output-to-input coefficients for a flipped occupancy image; alignment maps local meters into field meters."""
    tx, ty, yaw = alignment
    c, s = math.cos(yaw), math.sin(yaw)
    fx, fy = -left/ppm-tx, bottom/ppm-ty
    return (c/(ppm*resolution), -s/(ppm*resolution), (c*fx+s*fy-origin[0])/resolution,
            s/(ppm*resolution), c/(ppm*resolution), rows-(-s*fx+c*fy-origin[1])/resolution)


class FieldView:
    """Keep field layout and display alignment independently of localization/output authorization."""

    def __init__(self, config=None):
        """Load optional display-only config Path; without a session preset, wait for a confirmed field/local pose pair."""
        rules = json.loads((Path(__file__).resolve().parent.parent/'motion_rules.json').read_text(encoding='utf-8'))
        data = json.loads(Path(config).read_text(encoding='utf-8')) if config else {}
        self.size = tuple(data.get('field_size_m', rules['map_frame']['field_size_m']))
        self.zones = data.get('blue_zones', rules['blue_zones'])
        self.zone = data.get('start_zone')
        preset = data.get('initial_body_pose_m_rad')
        if len(self.size) != 2 or not all(math.isfinite(v) and v > 0 for v in self.size):
            raise ValueError('Display field size must contain two positive finite dimensions')
        if preset is not None and (self.zone not in (1, 2) or len(preset) != 3 or not all(math.isfinite(v) for v in preset)):
            raise ValueError('Display preset requires a blue-zone id and finite body x/y/yaw')
        # Cartographer starts its tracking/body frame at the local origin. This preset is only a display transform.
        self.preset = tuple(preset) if preset is not None else None
        self.confirmed = None

    @property
    def alignment(self):
        """Return the confirmed field transform when available, otherwise the explicitly labeled simulation display preset."""
        return self.confirmed if self.confirmed is not None else self.preset

    def confirm(self, local, field):
        """Compute one common display transform from time-matched estimated local and field poses."""
        self.confirmed = compose(field, inverse(local))

    def to_field(self, pose):
        """Transform local pose into display field coordinates, or return None until an alignment exists."""
        return compose(self.alignment, pose) if self.alignment is not None else None
