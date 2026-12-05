# Purpose: verify field display coordinates and occupancy raster rotation without ROS or hardware.
import json
import math
from pathlib import Path
import tempfile
import unittest

from map_view_geometry import FieldView, compose, image_affine, inverse


class FieldViewTests(unittest.TestCase):
    """Check independent geometric invariants of the display-only transform."""

    def test_blue_zone_and_motion(self):
        """Check both starts, westward travel and counterclockwise turning with local coordinates independent of the field."""
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder)/'view.json'
            for zone, y in [(1, 2.25), (2, .15)]:
                config.write_text(json.dumps({'start_zone': zone, 'initial_body_pose_m_rad': [2.245, y, math.pi]}))
                view = FieldView(config)
                x, actual_y, yaw = view.to_field((.2, 0, math.pi/2))
                self.assertAlmostEqual(x, 2.045)
                self.assertAlmostEqual(actual_y, y)
                self.assertAlmostEqual(yaw, -math.pi/2)
                self.assertEqual(view.size, (2.4, 2.4))
                self.assertAlmostEqual(view.size[0]/5, .48)

    def test_confirmed_alignment(self):
        """Require a general rotated/translated match to move map, path and pose through a single transform."""
        view = FieldView()
        self.assertIsNone(view.to_field((0, 0, 0)))
        local, field = (.8, -.3, -.7), (1.1, 1.9, .4)
        view.confirm(local, field)
        for actual, expected in zip(view.to_field(local), field):
            self.assertAlmostEqual(actual, expected)
        for actual in compose(view.alignment, inverse(view.alignment)):
            self.assertAlmostEqual(actual, 0.)

    def test_raster_inverse(self):
        """Check raster samples at independent local cell centers against canvas positions under three rotations and zooms."""
        origin, resolution, rows = (-1.7, -.6), .025, 120
        for yaw in (0., math.pi, .63):
            alignment = (2.245, .15, yaw)
            for ppm in (80., 230.):
                left, bottom = 47., 690.
                a, b, c, d, e, f = image_affine(alignment, origin, resolution, rows, left, bottom, ppm)
                for col, row in ((0, 0), (42, 13), (80, 119)):
                    local = (origin[0]+(col+.5)*resolution, origin[1]+(row+.5)*resolution, 0.)
                    x, y, _ = compose(alignment, local)
                    cx, cy = left+x*ppm, bottom-y*ppm
                    self.assertAlmostEqual(a*cx+b*cy+c, col+.5)
                    self.assertAlmostEqual(d*cx+e*cy+f, rows-row-.5)


if __name__ == '__main__':
    unittest.main()
