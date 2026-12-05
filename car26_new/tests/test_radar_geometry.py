# Purpose: reject noncircular obstacles and verify gyro-fixed translation using synthetic data.
import math
import os
import unittest
from pathlib import Path
from car26.gyro import WitParser, YawHistory
from car26.radar.geometry import RadarGeometry
from test_application import ROOT

SETTINGS = dict(minimum_points=5, iterations=128, tolerance_m=.008, minimum_inlier_ratio=.75,
                minimum_arc_deg=35, minimum_radius_m=.01, maximum_radius_m=1.0)


class GyroParserTests(unittest.TestCase):
    # ***
    # 函数名字：test_fragmented_frames_and_checksum_recovery
    # 函数作用：验证UART7角度分片解析、噪声重同步及坏校验拒绝。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_fragmented_frames_and_checksum_recovery(self):
        packet=bytearray([0x55,0x53,0,0,0,0,0,0x40,0,0]);packet.append(sum(packet)&255)
        parser=WitParser()
        self.assertEqual(parser.feed(b'noise'+packet[:5]),[])
        self.assertEqual(parser.feed(packet[5:]),[('yaw_deg',90)])
        bad=bytearray(packet);bad[-1]^=1
        self.assertEqual(parser.feed(bad+packet),[('yaw_deg',90)])
        self.assertGreater(parser.bad_checksums,0)

    # ***
    # 函数名字：test_wrap_interpolation_and_dropout_invalidation
    # 函数作用：验证跨±180度、雷达时刻插值及断流后不沿用旧锚点代数。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_wrap_interpolation_and_dropout_invalidation(self):
        history=YawHistory(.1)
        history.add(1,179);history.add(1.02,-179)
        self.assertAlmostEqual(history.at(1.01),1)
        self.assertIsNone(history.at(1.03))
        self.assertFalse(history.add(1.01,0))
        history.add(2,-178)
        self.assertEqual(history.generation,1)
        self.assertIsNone(history.at(1.02))


class RadarGeometryTests(unittest.TestCase):
    # ***
    # 函数名字：setUpClass
    # 函数作用：载入当前平台测试原生库，没有构建时明确跳过。
    # 参数意义与范围：cls：当前测试类。
    # ***
    @classmethod
    def setUpClass(cls):
        library=Path(os.environ.get('CAR26_RADAR_GEOMETRY_LIBRARY',ROOT/'native/lib/libcar26_radar_geometry.so'))
        if not library.exists():raise unittest.SkipTest('Build radar geometry for this platform first')
        cls.geometry=RadarGeometry(library)

    # ***
    # 函数名字：test_varied_diameters_partial_arcs_and_outliers
    # 函数作用：验证不同直径、部分可见圆弧及少量离群点仍能恢复圆心。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_varied_diameters_partial_arcs_and_outliers(self):
        for radius in [.025,.06,.2,.5]:
            with self.subTest(radius=radius):
                points=[(1+radius*math.cos(.2+i*2.5/29),-.4+radius*math.sin(.2+i*2.5/29)) for i in range(30)]
                points.extend([(2,3),(3,2)])
                found=self.geometry.circle(points,SETTINGS)
                self.assertIsNotNone(found)
                self.assertAlmostEqual(found['x_m'],1,places=5)
                self.assertAlmostEqual(found['y_m'],-.4,places=5)
                self.assertAlmostEqual(found['radius_m'],radius,places=5)

    # ***
    # 函数名字：test_walls_and_only_three_points_are_not_circle_evidence
    # 函数作用：拒绝直线、近直线噪声及只有三点的不可验证圆假设。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_walls_and_only_three_points_are_not_circle_evidence(self):
        self.assertIsNone(self.geometry.circle([(i*.01,1) for i in range(40)],SETTINGS))
        self.assertIsNone(self.geometry.circle([(i*.01,1+.0005*math.sin(i)) for i in range(40)],SETTINGS))
        self.assertIsNone(self.geometry.circle([(0,0),(1,0),(0,1)],SETTINGS))

    # ***
    # 函数名字：test_fixed_rotation_translation_and_wall_degeneracy
    # 函数作用：验证已知陀螺仪航向后只恢复平移，并拒绝平行墙退化及超限位移。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_fixed_rotation_translation_and_wall_degeneracy(self):
        reference=[(i*.04,0) for i in range(30)]+[(0,i*.04) for i in range(30)]
        current=[(x-.027,y+.019) for x,y in reference]
        settings=dict(association_m=.1,maximum_step_m=.2,minimum_pairs=20)
        found=self.geometry.translation(current,reference,(0,0),settings)
        self.assertIsNotNone(found)
        self.assertAlmostEqual(found['x_m'],.027,places=4)
        self.assertAlmostEqual(found['y_m'],-.019,places=4)
        wall=[(i*.04,0) for i in range(30)]
        self.assertIsNone(self.geometry.translation(wall,wall,(0,0),settings))
