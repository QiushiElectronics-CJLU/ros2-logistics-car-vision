# Purpose: guard CAD handedness and independent self-occlusion distances used to assess the Gazebo car.
import unittest
import numpy as np
from cad.prepare_car import body_coordinates
from create_car_world import self_ranges
from simple_car import scan_segments


class CarGeometryTests(unittest.TestCase):
    """Check geometric signs and distances using explicit independent configurations."""

    def test_right_handed_axes(self):
        """Tentative CAD -Z forward, -X left and +Y up must form a right-handed body frame."""
        forward, left, up = body_coordinates([[0, 0, -1], [-1, 0, 0], [0, 1, 0]], [0, 0, 0])
        np.testing.assert_allclose(forward, [1, 0, 0])
        np.testing.assert_allclose(np.cross(forward, left), up)
        np.testing.assert_allclose(up, [0, 0, 1])

    def test_segment_occlusion(self):
        """A wall 0.2 m ahead blocks only the forward cardinal ray."""
        segments = np.array([[[0.2, -0.1], [0.2, 0.1]]])
        ranges = self_ranges(segments, np.array([0, 0, 0.02]), 4, 0.05)
        self.assertAlmostEqual(ranges[2], 0.2)
        self.assertEqual([ranges[index] for index in [0, 1, 3]], [None, None, None])

    def test_wheel_scan_height_changes_shadow(self):
        """A transverse wheel's horizontal shadow narrows away from its axle and vanishes above its tire."""
        wheel = dict(shape='cylinder_y', center=[0.2, 0, 0.1], radius=0.1, length=0.06, flags=1)
        for height, front in [(0.1, 0.1), (0.16, 0.12)]:
            segments = scan_segments([wheel], height)
            distance = self_ranges(segments, np.array([0, 0, height]), 4, 0.05)[2]
            self.assertAlmostEqual(distance, front)
        self.assertEqual(len(scan_segments([wheel], 0.21)), 0)

    def test_radar_housing_does_not_block_own_scan(self):
        """The housing is visible in the GUI while its own scan ignores it; other body boxes still block rays."""
        parts = [dict(shape='box', center=[0, 0, 0.1], size=[0.2, 0.2, 0.1], flags=2),
                 dict(shape='box', center=[0.3, 0, 0.1], size=[0.1, 0.2, 0.1], flags=1)]
        distance = self_ranges(scan_segments(parts, 0.1), np.array([0, 0, 0.1]), 4, 0.05)[2]
        self.assertAlmostEqual(distance, 0.25)


if __name__ == '__main__':
    unittest.main()
