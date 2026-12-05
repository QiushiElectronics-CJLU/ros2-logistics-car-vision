# Purpose: verify blue-zone departure envelopes, unchanged laser extrinsics and separation of robot calibration from world truth.
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class StartZoneTests(unittest.TestCase):
    """Check the entire generated departure projection against the two independent blue rectangles."""

    def test_departures_and_calibration_separation(self):
        """Generate both presets; require rotated bounds inside each zone and no world pose in robot input."""
        here = Path(__file__).resolve().parent
        expected = json.loads((here / 'cad/logistics_car/gazebo/model.json').read_text(encoding='utf-8'))['sensor_position_body_m']
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.sdf'
            source.write_text('<sdf version="1.10"><world name="test"/></sdf>')
            for zone, ylow in [(1, 2.1), (2, 0.0)]:
                output = root / f'blue{zone}.sdf'
                subprocess.run([sys.executable, str(here / 'create_car_world.py'), '--world', str(source), '--output', str(output), '--start-zone', str(zone)], check=True)
                truth = json.loads(output.with_suffix('.truth.json').read_text(encoding='utf-8'))
                car = truth['car_model']
                bx, by, _, _, _, yaw = car['world_body_pose_m_rad']
                lower, upper = car['body_bounds_m']
                for x, y in itertools.product([lower[0], upper[0]], [lower[1], upper[1]]):
                    wx = bx + math.cos(yaw) * x - math.sin(yaw) * y
                    wy = by + math.sin(yaw) * x + math.cos(yaw) * y
                    self.assertTrue(2.1 - 1e-9 <= wx <= 2.4 + 1e-9)
                    self.assertTrue(ylow - 1e-9 <= wy <= ylow + .3 + 1e-9)
                self.assertLessEqual(upper[2], .4)
                robot = json.loads(output.with_suffix('.robot.json').read_text())
                self.assertEqual(set(robot), {'sensor_position_body_m', 'samples', 'self_ranges_m'})
                self.assertEqual(robot['sensor_position_body_m'], expected)
                view = json.loads(output.with_suffix('.view.json').read_text(encoding='utf-8'))
                self.assertEqual(view['start_zone'], zone)
                self.assertEqual(view['initial_body_pose_m_rad'], [bx, by, yaw])
                self.assertEqual(view['field_size_m'], [2.4, 2.4])
                sx = bx + math.cos(yaw) * expected[0] - math.sin(yaw) * expected[1]
                sy = by + math.sin(yaw) * expected[0] + math.cos(yaw) * expected[1]
                self.assertAlmostEqual(sx, truth['sensor_pose_m_rad'][0])
                self.assertAlmostEqual(sy, truth['sensor_pose_m_rad'][1])
                self.assertAlmostEqual(truth['sensor_pose_m_rad'][2], expected[2])


if __name__ == '__main__':
    unittest.main()
