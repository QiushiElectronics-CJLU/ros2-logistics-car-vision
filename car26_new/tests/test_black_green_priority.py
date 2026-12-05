# Purpose: verify black/green ambiguity handling and downstream material packets without devices.
from pathlib import Path
import unittest

from car26.camera.processing import filter_objects
from car26.communication.module import CommunicationModule
from car26.config import load_config
from car26.telemetry import Telemetry
from car26.types import Detection


ROOT = Path(__file__).resolve().parents[1]


class BlackGreenPriorityTests(unittest.TestCase):
    # ***
    # 函数名字：setUp
    # 函数作用：读取真实无雷达配置并建立低黑色置信度的四颜色候选。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def setUp(self):
        self.config = load_config(ROOT / 'projects/without_radar/config/board.json')
        self.settings = self.config.data['camera_processing']
        self.black = Detection('blackblock', .71, 0, 0, 100, 100)
        self.green = Detection('greenblock', .99, 50, 0, 150, 100)
        self.yellow = Detection('yellowblock', .9, 200, 0, 300, 100)
        self.red = Detection('redblock', .9, 400, 0, 500, 100)

    # ***
    # 函数名字：test_four_colors_at_threshold_keep_black_and_packet_has_three
    # 函数作用：验证四颜色在50%边界删除高置信度绿框，实际串口包只含黑黄红三类。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_four_colors_at_threshold_keep_black_and_packet_has_three(self):
        kept = filter_objects((self.green, self.yellow, self.red, self.black), 360, self.settings)
        self.assertEqual(kept, (self.yellow, self.red, self.black))
        output = bytearray()

        class Transport:
            # ***
            # 函数名字：write
            # 函数作用：收集真实通信模块输出的完整报文字节，无设备访问。
            # 参数意义与范围：self：模拟传输实例；value：待发送的bytes或兼容字节序列。
            # ***
            def write(self, value):
                output.extend(value)
                return len(value)

        comm = CommunicationModule({'write_timeout_s': 1}, Telemetry(), Transport())
        comm.send_detections(kept, self.settings, 640, 360)
        self.assertEqual(output[:3], b'[\x71\x03')
        self.assertEqual(set(output[3:-1:5]), {0x42, 0x44, 0x41})
        self.assertEqual(len(output), 19)

    # ***
    # 函数名字：test_four_colors_below_threshold_are_preserved
    # 函数作用：验证49%重叠不足阈值时四种颜色全部保留，不强制减少物块数。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_four_colors_below_threshold_are_preserved(self):
        green = Detection('greenblock', .99, 51, 0, 151, 100)
        detections = (self.black, green, self.yellow, self.red)
        self.assertEqual(filter_objects(detections, 360, self.settings), detections)

    # ***
    # 函数名字：test_containment_uses_smaller_box_area_and_is_order_independent
    # 函数作用：验证包含框按较小面积计重叠，黑绿输入顺序不改变优先级。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_containment_uses_smaller_box_area_and_is_order_independent(self):
        green = Detection('greenblock', .99, 20, 20, 70, 70)
        for detections in ((self.black, green), (green, self.black)):
            self.assertEqual(filter_objects(detections, 360, self.settings), (self.black,))

    # ***
    # 函数名字：test_undersized_black_does_not_remove_valid_green
    # 函数作用：验证黑框先经过统一面积筛选，不会压制真实有效的绿框。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_undersized_black_does_not_remove_valid_green(self):
        black = Detection('blackblock', .9, 50, 0, 70, 20)
        self.assertEqual(filter_objects((black, self.green), 360, self.settings), (self.green,))

    # ***
    # 函数名字：test_disabled_and_other_variant_keep_both
    # 函数作用：验证零或缺省关闭规则，且有雷达和独立物块配置未启用。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_disabled_and_other_variant_keep_both(self):
        settings = dict(self.settings, black_green_overlap=0)
        self.assertEqual(filter_objects((self.black, self.green), 360, settings), (self.black, self.green))
        settings.pop('black_green_overlap')
        self.assertEqual(filter_objects((self.black, self.green), 360, settings), (self.black, self.green))
        for name in ('config/board.json', 'projects/with_radar/config/board.json'):
            config = load_config(ROOT / name)
            self.assertEqual(config.data['camera_processing'].get('black_green_overlap', 0), 0)

    # ***
    # 函数名字：test_overlap_configuration_validation
    # 函数作用：验证阈值拒绝越界、非有限值和布尔值，并接受闭区间边界。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_overlap_configuration_validation(self):
        for value in (-.01, 1.01, float('nan'), float('inf'), True, '0.5', None):
            self.settings['black_green_overlap'] = value
            self.assertIn('INVALID_BLACK_GREEN_OVERLAP', self.config.validate())
        for value in (0, .5, 1):
            self.settings['black_green_overlap'] = value
            self.assertNotIn('INVALID_BLACK_GREEN_OVERLAP', self.config.validate())
