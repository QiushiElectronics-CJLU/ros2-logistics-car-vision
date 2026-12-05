# Purpose: verify scan-height station visibility and explicitly optional body-transparent SLAM fixtures without physical hardware.
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from field_geometry import planar_station_visibility


class ScanVisibilityTests(unittest.TestCase):
    """Check height gating and ensure test-mode geometry never changes calibrated sensor placement."""

    def test_station_height(self):
        """Both scoring areas remain visible/collidable in GUI but do not block a scan above their entire geometry."""
        models = Path(__file__).parent/'gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/models'
        for height in (.017618526144739168, .005):
            world = ET.fromstring('<world><include><uri>model://processing_station</uri><name>coarse</name><pose>1.2 .075 0 0 0 0</pose></include>'
                                  '<include><uri>model://processing_station</uri><name>temporary</name><pose>.075 1.2 0 0 0 1.5707963267948966</pose></include></world>')
            records = planar_station_visibility(world, models, height)
            self.assertEqual(len(records), 2)
            for model in world.findall('model'):
                self.assertIsNotNone(model.find('link/collision'))
                pad = model.find("link/visual[@name='station_pad']")
                if height > .0102:
                    self.assertTrue(all(visual.findtext('visibility_flags') == '2' for visual in model.findall('link/visual')))
                else:
                    self.assertIsNone(pad.find('visibility_flags'))
            self.assertAlmostEqual(records[0]['top_z_m'], .0102)

    def test_floor_is_below_scan(self):
        """Keep the full field floor collision while excluding every floor/paint visual below the horizontal laser plane."""
        models = Path(__file__).parent/'gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/models'
        world = ET.fromstring('<world><include><uri>model://competition_field</uri><name>field</name></include></world>')
        records = planar_station_visibility(world, models, .017618526144739168)
        self.assertTrue(all(v.findtext('visibility_flags') == '2' for v in world.findall('model/link/visual')))
        self.assertIsNotNone(world.find('model/link/collision'))
        self.assertAlmostEqual(records[0]['top_z_m'], .0002)

    def test_explicit_body_modes(self):
        """Compare all three car modes: identical pose/extrinsics and geometry, wheel visibility and matching ray masks."""
        here = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root/'source.sdf'
            source.write_text('<sdf version="1.10"><world name="test"/></sdf>')
            records = {}
            for mode in ('model', 'wheels', 'disabled'):
                output = root/f'{mode}.sdf'
                subprocess.run([sys.executable, str(here/'create_car_world.py'), '--world', str(source),
                                '--output', str(output), '--start-zone', '1', '--body-occlusion', mode], check=True)
                truth = json.loads(output.with_suffix('.truth.json').read_text())
                robot = json.loads(output.with_suffix('.robot.json').read_text())
                records[mode] = (truth, robot)
                self.assertEqual(set(robot), {'sensor_position_body_m', 'samples', 'self_ranges_m'})
                if mode == 'disabled':
                    self.assertTrue(all(v is None for v in robot['self_ranges_m']))
                    visuals = ET.parse(output).findall("world/model[@name='logistics_car']/link/visual")
                    self.assertEqual(len(visuals), 16)
                    self.assertTrue(all(v.findtext('visibility_flags') == '2' for v in visuals))
                else:
                    self.assertTrue(any(v is not None for v in robot['self_ranges_m']))
                    if mode == 'wheels':
                        visuals = ET.parse(output).findall("world/model[@name='logistics_car']/link/visual")
                        visible = [v.get('name') for v in visuals if v.findtext('visibility_flags') == '1']
                        self.assertEqual(set(visible), {'wheel_front_left', 'wheel_front_right', 'wheel_rear_left', 'wheel_rear_right'})
                        self.assertEqual(truth['car_model']['scan_plane_segments'], 16)
                        self.assertEqual(robot['sensor_position_body_m'], records['model'][1]['sensor_position_body_m'])
                        self.assertEqual(truth['sensor_pose_m_rad'], records['model'][0]['sensor_pose_m_rad'])
            self.assertEqual(records['model'][0]['sensor_pose_m_rad'], records['disabled'][0]['sensor_pose_m_rad'])
            self.assertEqual(records['model'][1]['sensor_position_body_m'], records['disabled'][1]['sensor_position_body_m'])
            self.assertEqual(records['model'][0]['car_model']['body_bounds_m'], records['disabled'][0]['car_model']['body_bounds_m'])


if __name__ == '__main__':
    unittest.main()
