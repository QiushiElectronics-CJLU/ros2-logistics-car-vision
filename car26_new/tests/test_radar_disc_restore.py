# Purpose: verify the radar-only disc fit and preserve the default materials algorithm without devices.
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import numpy as np

from car26.camera.disc import validate_disc_centering
from car26.camera.module import CameraModule
from car26.config import load_config
from car26.telemetry import Telemetry

ROOT = Path(__file__).resolve().parents[1]


class RadarDiscRestoreTests(unittest.TestCase):
    # ***
    # 函数名字：test_radar_uses_original_image_and_native_paths
    # 函数作用：验证有雷达圆盘定位不依赖物块，未检出继续搜索，原图拟合成功返回既定偏差。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_radar_uses_original_image_and_native_paths(self):
        config = load_config(ROOT/'projects/with_radar/config/board.json')
        self.assertEqual(config.data['disc_centering']['method'], 'outer_edge')
        self.assertEqual(validate_disc_centering(config, False), [])
        camera = CameraModule(config, Telemetry())
        camera._set_recognition_mode('block')
        camera.capture_profile = 'disc'
        image = np.zeros((360, 640, 3), np.uint8)
        with patch('car26.camera.module.time.monotonic', return_value=10):
            self.assertTrue(camera.request_disc())
        finder = Mock()
        finder.find.side_effect = [None, {'offset': [12.4, -8.6]}]
        with patch('car26.camera.module.DiscFinder', return_value=finder) as native, \
             patch('car26.camera.module.MaterialDiscFinder') as materials:
            self.assertEqual(camera._measure_disc(image, 11)[:3], (0, None, None))
            self.assertEqual(camera._measure_disc(image, 12)[:2], (1, (12, -9)))
            self.assertIs(finder.find.call_args.args[0], image)
            native.assert_called_once_with(ROOT/'native/lib/libcar26_disc.so', ROOT/'config/disc.json')
            materials.assert_not_called()

    # ***
    # 函数名字：test_missing_method_preserves_materials_default
    # 函数作用：验证未显式选择外缘算法的配置继续调用物块推算，不改变无雷达既有行为。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_missing_method_preserves_materials_default(self):
        config = load_config(ROOT/'config/board.json')
        self.assertNotIn('method', config.data['disc_centering'])
        camera = CameraModule(config, Telemetry())
        camera._set_recognition_mode('block')
        camera.capture_profile = 'disc'
        image = np.zeros((360, 640, 3), np.uint8)
        with patch('car26.camera.module.time.monotonic', return_value=10):
            self.assertTrue(camera.request_disc())
        finder = Mock()
        finder.find.return_value = None
        with patch('car26.camera.module.MaterialDiscFinder', return_value=finder), \
             patch('car26.camera.module.DiscFinder') as native:
            self.assertEqual(camera._measure_disc(image, 11)[:3], (0, None, None))
            self.assertEqual(len(finder.find.call_args.args), 4)
            native.assert_not_called()
