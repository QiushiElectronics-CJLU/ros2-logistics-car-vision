# Purpose: verify native backend selection preserves project coordinate rules and closes after pending prefetch.
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from car26.config import load_config
from car26.camera.detector import BpuDetector

ROOT=Path(__file__).resolve().parents[1]


class NativeBpuTests(unittest.TestCase):
    # ***
    # 函数名字：test_shared_library_paths
    # 函数作用：核对根配置与两分项目均引用同一原生库和0.7阈值。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_shared_library_paths(self):
        for name in ('config/board-object.json','projects/without_radar/config/board.json','projects/with_radar/config/board.json'):
            config=load_config(ROOT/name)
            settings=config.data['models']['object']
            self.assertEqual(config.path(settings['native_library']),ROOT/'native/lib/libcar26_bpu.so')
            self.assertEqual(settings['score_threshold'],.7)

    # ***
    # 函数名字：test_native_lifecycle_and_coordinates
    # 函数作用：验证配置选择原生后端、预取调用次数、原有坐标取整和幂等释放。
    # 参数意义与范围：self：当前测试实例；不打开真实设备。
    # ***
    def test_native_lifecycle_and_coordinates(self):
        config=load_config(ROOT/'config/board-object.json')
        with patch('car26.camera.native_bpu.NativeBpu') as constructor:
            native=constructor.return_value
            native.forward.return_value=([(0,.9,np.array([100.,150.,140.,190.]))],{'forward_ms':1.,'outputs_ms':.1})
            detector=BpuDetector(config,config.data['models']['object'])
            called=[]
            try:
                detections=detector.detect(np.zeros((360,640,3),np.uint8),lambda:called.append(True))
                self.assertEqual(len(called),1)
                self.assertEqual(len(detections),1)
                self.assertEqual((detections[0].label,detections[0].x1,detections[0].y1,detections[0].x2,detections[0].y2),('redblock',100,10,140,50))
                self.assertTrue(detector.metrics['overlapped'])
            finally:
                detector.close()
                detector.close()
            native.close.assert_called_once()
            with self.assertRaisesRegex(RuntimeError,'INFERENCE_CLOSED'):
                detector.detect(np.zeros((360,640,3),np.uint8))
