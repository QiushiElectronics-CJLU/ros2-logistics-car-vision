# Purpose: verify inverted-triangle reconstruction, short stability windows and request isolation.
import math
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from car26.camera.material_disc import MaterialDiscFinder, validate_material_settings
from car26.camera.module import CameraModule
from car26.config import load_config
from car26.telemetry import Telemetry
from car26.types import Detection

ROOT = Path(__file__).resolve().parents[1]


# ***
# 函数名字：blocks
# 函数作用：生成中心位于给定坐标的人工物块检测框。
# 参数意义与范围：points：有限二维像素坐标序列；shift：水平方向平移像素，默认0。
# ***
def blocks(points, shift=0):
    return tuple(Detection('redblock', .9, x-10+shift, y-10, x+10+shift, y+10) for x, y in points)


class MaterialDiscTests(unittest.TestCase):
    # ***
    # 函数名字：test_three_materials_direct_centroid_and_scaling
    # 函数作用：验证三个物块一帧直接取中心并映射到720p，不混入标靶或错误像素尺度。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_three_materials_direct_centroid_and_scaling(self):
        finder = MaterialDiscFinder({})
        detections = blocks(((220,120),(420,120),(320,293)))
        detections += (Detection('targetTwo', .99, 10,10,50,50),)
        result = finder.find(detections, (640,360), (1280,720), 1)
        self.assertEqual(result['method'], 'three_materials')
        self.assertAlmostEqual(result['center'][0], 640)
        self.assertAlmostEqual(result['center'][1], 1066/3)
        self.assertEqual(result['stable_frames'], 1)

    # ***
    # 函数名字：test_each_two_point_edge_has_correct_missing_side
    # 函数作用：逐一验证水平边、左斜边和右斜边均在正确侧重建同一中心，默认第3帧输出。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_each_two_point_edge_has_correct_missing_side(self):
        points = ((220,120),(420,120),(320,120+100*math.sqrt(3)))
        expected = (320,120+100/math.sqrt(3))
        for indices in ((0,1),(0,2),(1,2)):
            finder = MaterialDiscFinder({})
            marks = blocks(tuple(points[i] for i in indices))
            self.assertIsNone(finder.find(marks,(640,360),(1280,720),1))
            self.assertIsNone(finder.find(tuple(reversed(marks)),(640,360),(1280,720),1.033))
            result = finder.find(marks,(640,360),(1280,720),1.066)
            np.testing.assert_allclose(result['center'],np.array(expected)*2,atol=1e-8)
            self.assertEqual(result['stable_frames'],3)

    # ***
    # 函数名字：test_unusable_counts_angles_and_collinearity
    # 函数作用：验证单物块、额外物块、斜角不符及三点共线不产生模拟中心。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_unusable_counts_angles_and_collinearity(self):
        for points in ((),((100,100),),((100,100),(200,200)),
                       ((100,100),(200,100),(300,100)),
                       ((100,100),(200,100),(300,100),(400,100))):
            finder = MaterialDiscFinder({})
            for i in range(5):
                self.assertIsNone(finder.find(blocks(points),(640,360),(1280,720),1+i*.033))

    # ***
    # 函数名字：test_motion_anchor_gap_and_loss_reset_window
    # 函数作用：验证累积缓慢漂移、快速移动、间隔过大、重复时间戳及丢失都会重置稳定窗口。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_motion_anchor_gap_and_loss_reset_window(self):
        pair = ((220,120),(420,120))
        finder = MaterialDiscFinder({})
        for i, shift in enumerate((0,2,4,6,8,10)):
            self.assertIsNone(finder.find(blocks(pair,shift),(640,360),(1280,720),1+i*.033))
        for stamp, points in ((2,pair),(2,pair),(3,pair),(3.033,()),(3.066,pair)):
            self.assertIsNone(finder.find(blocks(points),(640,360),(1280,720),stamp))

    # ***
    # 函数名字：test_configurable_two_to_five_frames
    # 函数作用：验证2～5帧各配置恰好在指定帧数完成，非法配置被拒绝。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_configurable_two_to_five_frames(self):
        marks = blocks(((220,120),(420,120)))
        for count in range(2,6):
            finder = MaterialDiscFinder({'stable_frames':count})
            for index in range(count):
                result = finder.find(marks,(640,360),(1280,720),1+index*.033)
                self.assertEqual(result is not None,index==count-1)
        for value in (1,6,True,3.0):
            with self.assertRaises(ValueError):
                validate_material_settings({'stable_frames':value})

    # ***
    # 函数名字：test_real_measurement_waits_and_new_request_starts_fresh
    # 函数作用：通过正式测量接口验证真实几何结果、三帧等待和新请求不继承旧窗口。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_real_measurement_waits_and_new_request_starts_fresh(self):
        module = CameraModule(load_config(ROOT/'config/board-object.json'),Telemetry())
        module.configuration.data['disc_centering']['method'] = 'materials'
        module._set_recognition_mode('block')
        module.capture_profile = 'disc'
        image = np.zeros((720,1280,3),np.uint8)
        marks = blocks(((220,120),(420,120)))
        with patch('car26.camera.module.time.monotonic', return_value=1):
            self.assertTrue(module.request_disc())
        for i in range(3):
            completed, delta, result, _ = module._measure_disc(image,1.01+i*.033,marks,(640,360))
            self.assertEqual(completed,1 if i==2 else 0)
        self.assertEqual(delta,(0,-5))
        self.assertEqual(result['method'],'two_materials')
        module._set_recognition_mode('target')
        module.configuration.data['disc_centering']['method'] = 'materials'
        module._set_recognition_mode('block')
        with patch('car26.camera.module.time.monotonic', return_value=2):
            self.assertTrue(module.request_disc())
        self.assertEqual(module._measure_disc(image,2.01,marks,(640,360))[:2],(0,None))

    # ***
    # 函数名字：test_material_configuration_is_validated_in_formal_flow
    # 函数作用：验证正式配置接收2～5帧，并在启动前拒绝超范围值。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_material_configuration_is_validated_in_formal_flow(self):
        config = load_config(ROOT/'config/board-object.json')
        config.data['disc_centering']['method'] = 'materials'
        config.data['disc_centering']['materials']['stable_frames'] = 6
        self.assertIn('DISC_MATERIAL_STABLE_FRAMES',config.validate())
