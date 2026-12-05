# Purpose: guard the simulated ROS-to-C1 orientation, invalid-return and stream framing contracts.
import math
from pathlib import Path
import sys
import unittest

from c1_profile import evaluate_scan, load_profile, standard_packet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src' / 'car26_system'))
from car26.radar.processing import point_xy
from car26.radar.protocol import StandardParser


class C1AdapterTests(unittest.TestCase):
    """Exercise the existing project parser with independent known physical directions."""

    def test_cardinal_directions(self):
        """ROS front/left/back/right must preserve body coordinates after clockwise encoding."""
        packet = standard_packet([3, 4, 1, 2], -math.pi, math.pi / 2, load_profile())
        decoded = StandardParser().feed(packet)
        self.assertEqual([point.angle_deg for _, point in decoded], [0, 90, 180, 270])
        for (_, point), expected in zip(decoded, [(1, 0), (0, -4), (-3, 0), (0, 2)]):
            actual = point_xy(point)
            self.assertAlmostEqual(actual[0], expected[0])
            self.assertAlmostEqual(actual[1], expected[1])
        self.assertEqual([first for first, _ in decoded], [True, False, False, False])

    def test_fragmented_uart_stream(self):
        """Five-byte Standard nodes must survive arbitrary simulated UART chunk boundaries."""
        packet = standard_packet([1, 2, 3, 4], -math.pi, math.pi / 2, load_profile())
        parser = StandardParser()
        decoded = []
        for index in range(0, len(packet), 3):
            decoded.extend(parser.feed(packet[index:index + 3]))
        self.assertEqual(len(decoded), 4)
        self.assertEqual(parser.dropped_bytes, 0)
        self.assertEqual(len(parser.buffer), 0)

    def test_invalid_returns_are_excluded(self):
        """Missing and out-of-range rays must not become obstacles or artificial near points."""
        result = evaluate_scan([math.inf, math.nan, 0.04, 12.01], -math.pi,
                               math.pi / 2, load_profile())
        self.assertEqual(result['protocol_nodes'], 4)
        self.assertEqual(result['valid_points'], 0)
        self.assertEqual(result['obstacles'], [])

    def test_left_obstacle_stays_left(self):
        """A three-ray obstacle at ROS +90 degrees must cluster on positive body Y."""
        result = evaluate_scan([1, 1, 1], math.pi / 2 - 0.01, 0.01, load_profile())
        self.assertEqual(len(result['obstacles']), 1)
        obstacle = result['obstacles'][0]
        self.assertAlmostEqual(obstacle['x_m'], 0, places=3)
        self.assertGreater(obstacle['y_m'], 0.99)
        self.assertEqual(obstacle['point_count'], 3)


if __name__ == '__main__':
    unittest.main()
