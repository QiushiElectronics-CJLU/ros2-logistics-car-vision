# Purpose: verify coarse-angle smoothing, angular wrapping and unchanged pose coordinates/fine tracking.
import math
import unittest
from unittest.mock import Mock, patch
import numpy as np

from car26.application import Application
from car26.camera.angle_filter import AngleKalman
from car26.camera.focus import target_geometry
from car26.camera.module import CameraModule
from car26.config import load_config
from car26.telemetry import Telemetry
from car26.types import CameraFrame, Detection
from test_application import ROOT


class AngleFilterTests(unittest.TestCase):
    # ***
    # 函数名字：test_kalman_step_and_sample_interval
    # 函数作用：用独立标量公式核对卡尔曼更新及真实帧间隔带来的响应差异。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_kalman_step_and_sample_interval(self):
        fast, slow = AngleKalman(), AngleKalman()
        for f in (fast, slow):
            self.assertEqual(f.update(2.0, 1.0), 2.0)
        expected = 2 + (1+.1)/(1+.1+1)*4
        self.assertAlmostEqual(fast.update(6.0, 1+1/30), expected)
        self.assertGreater(slow.update(6.0, 1.5), fast.angle)

    # ***
    # 函数名字：test_noise_reduction_and_step_tracking
    # 函数作用：验证稳定角度的交替观测噪声被抑制，真实阶跃仍能在有限帧内跟随。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_noise_reduction_and_step_tracking(self):
        f = AngleKalman()
        outputs = [f.update(5+(-1)**i, i/30) for i in range(100)]
        rms = math.sqrt(sum((v-5)**2 for v in outputs[20:])/80)
        self.assertLess(rms, .25)
        for i in range(100, 115):
            value = f.update(10, i/30)
        self.assertLess(abs(value-10), .1)

    # ***
    # 函数名字：test_half_turn_boundary_is_not_averaged_to_zero
    # 函数作用：验证±90度跨界按连线180度周期更新，保留线上合法角度范围。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_half_turn_boundary_is_not_averaged_to_zero(self):
        for first, second in ((89., -89.), (-89., 89.)):
            f = AngleKalman()
            self.assertEqual(f.update(first, 1), first)
            result = f.update(second, 1.04)
            self.assertGreater(abs(result), 88)
            self.assertTrue(-90 <= result < 90)

    # ***
    # 函数名字：test_missing_gap_cancel_and_nonmonotonic_time_reset
    # 函数作用：验证缺失、不合法观测、长间隔、模式重置和倒退时间均不继承旧角度。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_missing_gap_cancel_and_nonmonotonic_time_reset(self):
        for missing in (None, float('nan'), float('inf')):
            f = AngleKalman()
            f.update(20, 1)
            self.assertIsNone(f.update(missing, 1.04))
            self.assertEqual(f.update(-10, 1.08), -10)
        f = AngleKalman()
        f.update(20, 1)
        self.assertEqual(f.update(-10, 2.1), -10)
        self.assertEqual(f.update(5, 2), 5)
        f.reset()
        self.assertEqual(f.update(-7, 2.04), -7)

    # ***
    # 函数名字：test_camera_filters_only_coarse_alpha_and_keeps_raw_seed_boxes
    # 函数作用：通过生产采集循环验证粗定位α被滤波，检测框、快照、坐标及精定位发送不变。
    # 参数意义与范围：self：当前测试实例；所有设备与检测器均为Mock，不访问硬件。
    # ***
    def test_camera_filters_only_coarse_alpha_and_keeps_raw_seed_boxes(self):
        cfg = load_config(ROOT/'config/board-object.json')
        cfg.data['hmi']['enabled'] = False
        cfg.data['cameras']['object']['uvc_controls'] = {}
        module = CameraModule(cfg, Telemetry())
        state = {'reads': 0}
        frames, raw_boxes, seeds = [], [], []

        # ***
        # 函数名字：read
        # 函数作用：提供两个640×360人工帧，并在第二轮结束后停止采集。
        # 参数意义与范围：无。
        # ***
        def read():
            state['reads'] += 1
            if state['reads'] == 2:
                module.stop_event.set()
            return True, np.zeros((360,640,3), np.uint8)

        # ***
        # 函数名字：detect
        # 函数作用：构造两组原始三标靶框，标靶二中心固定，原始角度分别为0和约5.71度。
        # 参数意义与范围：image：640×360人工BGR图像。
        # ***
        def detect(image):
            slope = 0 if not raw_boxes else .1
            marks = tuple(Detection(label,.9,x-25,100+slope*(x-320)-25,
                                    x+25,100+slope*(x-320)+25)
                          for label,x in [('targetOne',100),('targetTwo',320),('targetThree',540)])
            raw_boxes.append(marks)
            return marks

        # ***
        # 函数名字：make_frame
        # 函数作用：保留生产代码实际发布的不可变相机帧供核对。
        # 参数意义与范围：args和kwargs：CameraFrame构造参数。
        # ***
        def make_frame(*args, **kwargs):
            frame = CameraFrame(*args, **kwargs)
            frames.append(frame)
            seeds.append(module.latest_yolo[4])
            return frame

        capture = Mock()
        capture.read.side_effect = read
        detector = Mock(supports_prefetch=False, metrics={})
        detector.detect.side_effect = detect
        with patch.object(module,'_open_capture',return_value=capture), \
             patch.object(module,'_stream_controls'), \
             patch('car26.camera.module.BpuDetector',return_value=detector), \
             patch('car26.camera.module.CameraFrame',side_effect=make_frame):
            module._capture('object')
        self.assertIsNone(module.error)
        self.assertEqual(len(frames), 2)
        raw_alpha, _ = target_geometry(raw_boxes[-1])
        self.assertEqual(frames[0].target_alpha, 0)
        self.assertTrue(0 < frames[1].target_alpha < raw_alpha)
        self.assertEqual(frames[-1].detections, raw_boxes[-1])
        self.assertEqual(seeds[-1], raw_boxes[-1])
        app = Application(cfg)
        app.communication = Mock()
        app._object_frame(frames[-1])
        app.communication.send_alignment.assert_called_once_with(frames[-1].target_alpha, (0,-80), 0)
        app.communication.reset_mock()
        fine = CameraFrame('object',3,0,1280,720,focus_active=True,
                           target_alpha=5.71,focus_delta=(12,-9))
        app._object_frame(fine)
        app.communication.send_alignment.assert_called_once_with(5.71, (12,-9), 1)


if __name__ == '__main__':
    unittest.main()
