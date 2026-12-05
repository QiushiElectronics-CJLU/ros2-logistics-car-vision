# Purpose: verify scoped restoration of the original turntable outer-edge fit without hardware.
import io
import json
import runpy
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from car26.camera.disc import validate_disc_centering
from car26.camera.module import CameraModule
from car26.config import load_config
from car26.telemetry import Telemetry

ROOT = Path(__file__).resolve().parents[1]


class DiscRestoreTests(unittest.TestCase):
    # ***
    # 函数名字：test_scoped_method_and_native_dependencies
    # 函数作用：验证本地显式选择外缘拟合的配置及启动依赖校验，板端部署范围另见交付记录。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_scoped_method_and_native_dependencies(self):
        for name in ('projects/without_radar/config/board.json', 'config/board-object.json'):
            config = load_config(ROOT/name)
            if name.startswith('projects/without_radar/'):
                self.assertEqual(config.data['disc_centering']['method'],'material_angle')
                self.assertEqual(validate_disc_centering(config,False),[])
                continue
            self.assertEqual(config.data['disc_centering']['method'], 'outer_edge')
            self.assertEqual(validate_disc_centering(config, False), [])
            with patch('pathlib.Path.is_file', return_value=False):
                self.assertEqual(validate_disc_centering(config, True), [
                    'DISC_CENTERING_FILE_MISSING:native_library',
                    'DISC_CENTERING_FILE_MISSING:parameter_file'])
            config.data['disc_centering']['method'] = 'invalid'
            self.assertIn('INVALID_DISC_CENTERING_METHOD', config.validate())
        radar = load_config(ROOT/'projects/with_radar/config/board.json')
        self.assertEqual(radar.data['disc_centering'].get('method', 'materials'), 'outer_edge')

    # ***
    # 函数名字：test_native_fit_uses_current_image_without_materials
    # 函数作用：验证没有物块也能拟合当前原图，未检出不复用旧结果，且不调用物块推算器。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_native_fit_uses_current_image_without_materials(self):
        module = CameraModule(load_config(ROOT/'config/board-object.json'), Telemetry())
        module._set_recognition_mode('block')
        module.capture_profile = 'disc'
        image = np.zeros((360, 640, 3), np.uint8)
        with patch('car26.camera.module.time.monotonic', return_value=10):
            self.assertTrue(module.request_disc())
        finder = Mock()
        finder.find.side_effect = [None, {'offset': [12.4, -8.6]}]
        with patch('car26.camera.module.DiscFinder', return_value=finder) as native, \
             patch('car26.camera.module.MaterialDiscFinder') as materials:
            self.assertEqual(module._measure_disc(image, 11)[:3], (0, None, None))
            completed, delta, result, _ = module._measure_disc(image, 12)
            self.assertEqual((completed, delta), (1, (12, -9)))
            self.assertIsNotNone(result)
            self.assertIs(finder.find.call_args.args[0], image)
            native.assert_called_once_with(ROOT/'native/lib/libcar26_disc.so', ROOT/'config/disc.json')
            materials.assert_not_called()

    # ***
    # 函数名字：test_offline_preview_uses_native_fit
    # 函数作用：验证圆盘测试单图直接调用原图外缘拟合，输出真实拟合结果且不加载YOLO。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_offline_preview_uses_native_fit(self):
        main = runpy.run_path(str(ROOT/'scripts/disc_preview.py'))['main']
        finder = Mock()
        finder.find.return_value = {'center': [330, 170], 'offset': [10, -10]}
        image = np.zeros((360, 640, 3), np.uint8)
        output = io.StringIO()
        with patch('sys.argv', ['disc_preview.py', '--image', 'scene.jpg']), \
             patch('cv2.imread', return_value=image), \
             patch.dict(main.__globals__, DiscFinder=Mock(return_value=finder)), \
             patch('car26.camera.detector.BpuDetector') as detector, patch('sys.stdout', output):
            main()
        self.assertEqual(json.loads(output.getvalue()), {'detected': True, 'disc': finder.find.return_value})
        finder.find.assert_called_once_with(image)
        detector.assert_not_called()
