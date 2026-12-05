# Purpose: verify one post-command triangle frame, signed alpha encoding, single replies and no temporal waiting.
import itertools
import math
from pathlib import Path
import unittest
from unittest.mock import Mock,patch

import numpy as np

from car26.application import Application
from car26.camera.disc import draw_disc
from car26.camera.material_angle import MaterialAngleFinder
from car26.camera.module import CameraModule
from car26.communication.module import CommunicationModule
from car26.communication.protocol import disc_angle_frame
from car26.config import load_config
from car26.telemetry import Telemetry
from car26.types import CameraFrame,Detection

ROOT=Path(__file__).resolve().parents[1]


# ***
# 函数名字：triangle
# 函数作用：生成绕图像中心旋转的三个物块检测框，用于已知角度的几何验证。
# 参数意义与范围：angle：测试偏转角度，范围[-55,55]；同类别框也允许作为三个独立物块。
# ***
def triangle(angle):
    t=math.radians(angle)
    points=((-100,-100/math.sqrt(3)),(100,-100/math.sqrt(3)),(0,200/math.sqrt(3)))
    boxes=[]
    for x,y in points:
        cx,cy=320+x*math.cos(t)-y*math.sin(t),180+x*math.sin(t)+y*math.cos(t)
        boxes.append(Detection('redblock',.95,cx-25,cy-25,cx+25,cy+25))
    return tuple(boxes)


class MaterialAngleTests(unittest.TestCase):
    # ***
    # 函数名字：test_single_frame_rotation_sign_order_and_scaling
    # 函数作用：验证第一帧直接返回正负偏转角、不要求初始水平、不依赖类别顺序，也不输出dx/dy。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_single_frame_rotation_sign_order_and_scaling(self):
        for angle in (-55,-30,-10,0,10,30,55):
            for order in itertools.permutations(triangle(angle)):
                finder=MaterialAngleFinder({})
                result=finder.find(order,(640,360),(1280,720),10.)
                self.assertIsNotNone(result)
                self.assertAlmostEqual(result['alpha'],angle,places=9)
                self.assertNotIn('offset',result)
                self.assertNotIn('center',result)
                self.assertEqual(finder.frames,1)
                self.assertEqual(result['bottom'][1],max(point[1] for point in result['observed']))

    # ***
    # 函数名字：test_missing_extra_targets_and_degenerate_geometry
    # 函数作用：拒绝少于或多于三个物块、共线及下顶点歧义，不沿用上一帧结果；标靶不参与计数。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_missing_extra_targets_and_degenerate_geometry(self):
        finder=MaterialAngleFinder({})
        marks=triangle(12)
        self.assertIsNotNone(finder.find(marks,(640,360),(640,360),1))
        for values in ((),marks[:1],marks[:2],marks+marks[:1],
                       tuple(Detection('greenblock',.9,x-10,90,x+10,110) for x in (100,200,300))):
            self.assertIsNone(finder.find(values,(640,360),(640,360),2))
        extra=Detection('targetTwo',.99,1,1,20,20)
        self.assertAlmostEqual(finder.find(marks+(extra,),(640,360),(640,360),3)['alpha'],12)

    # ***
    # 函数名字：test_signed_wire_and_communication
    # 函数作用：验证原0x61帧结构的单角度替换、0.01度小端编码及非法数值拒绝。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_signed_wire_and_communication(self):
        self.assertEqual(disc_angle_frame(12.34),bytes.fromhex('5b 61 2c d2 04 5d'))
        self.assertEqual(disc_angle_frame(-12.34),bytes.fromhex('5b 61 2c 2e fb 5d'))
        self.assertEqual(disc_angle_frame(0),bytes.fromhex('5b 61 2c 00 00 5d'))
        for invalid in (True,None,float('nan'),float('inf'),-91,90):
            with self.assertRaises(ValueError):
                disc_angle_frame(invalid)
        comm=CommunicationModule({},Telemetry(),Mock())
        with patch.object(comm,'send') as send:
            comm.send_disc_angle(-12.34)
            send.assert_called_once_with(bytes.fromhex('5b 61 2c 2e fb 5d'))

    # ***
    # 函数名字：test_application_sends_alpha_once_without_offset
    # 函数作用：验证0度也是有效结果，重复相机结果只回复一次，缺物块时不发送零角度。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_application_sends_alpha_once_without_offset(self):
        app=Application(load_config(ROOT/'projects/without_radar/config/board.json'))
        app.communication=Mock()
        frame=CameraFrame('object',1,10,640,360,disc_request_id=1,disc_alpha=0.,disc_delta=(99,99))
        app._object_frame(frame)
        app._object_frame(frame)
        app._object_frame(CameraFrame('object',2,11,640,360,disc_request_id=2))
        app.communication.send_disc_angle.assert_called_once_with(0.)
        app.communication.send_disc_offset.assert_not_called()

    # ***
    # 函数名字：test_capture_consumes_one_post_command_frame_even_when_missing
    # 函数作用：验证正式相机流程仅对指令后一张新帧计算，无100ms等待，失败不重试且YOLO持续运行。
    # 参数意义与范围：self：当前测试实例；成功和缺物块两种输入分别验证。
    # ***
    def test_capture_consumes_one_post_command_frame_even_when_missing(self):
        for missing in (False,True):
            cfg=load_config(ROOT/'projects/without_radar/config/board.json')
            cfg.data['target_focus']['enabled']=False
            cfg.data['hmi']['enabled']=False
            cfg.data['recording']['enabled']=False
            cfg.data['cameras']['object']['uvc_controls']={}
            camera=CameraModule(cfg,Telemetry())
            cap,detector=Mock(),Mock()
            sequence=0
            completed=[]

            # ***
            # 函数名字：read_frame
            # 函数作用：第一帧读取过程中登记请求，第二帧作为唯一测量帧，第三帧取走完成事件。
            # 参数意义与范围：无。
            # ***
            def read_frame():
                nonlocal sequence
                sequence+=1
                if sequence==1:
                    self.assertTrue(camera.request_disc())
                if sequence==3:
                    completed.append(camera.result())
                if sequence==5:
                    camera.stop_event.set()
                return True,np.full((360,640,3),sequence,np.uint8)

            # ***
            # 函数名字：detect
            # 函数作用：仅在第二帧按测试参数模拟物块缺失，后续帧恢复三个物块以证明不会自动重试。
            # 参数意义与范围：image：当前640×360的BGR测试帧。
            # ***
            def detect(image):
                return triangle(12)[:2] if missing and int(image[0,0,0])==2 else triangle(12)

            cap.read.side_effect=read_frame
            detector.detect.side_effect=detect
            with patch.object(camera,'_open_capture',return_value=cap),patch.object(camera,'_stream_controls'), \
                 patch('car26.camera.module.BpuDetector',return_value=detector), \
                 patch('car26.camera.module.DiscFinder') as outer,patch('car26.camera.module.MaterialDiscFinder') as center:
                camera._capture('object')
            self.assertIsNone(camera.error)
            self.assertEqual(camera.disc_processed_frames,1)
            self.assertEqual(detector.detect.call_count,5)
            self.assertEqual(completed[0].disc_request_id,1)
            self.assertIsNone(completed[0].disc_delta)
            if missing:
                self.assertIsNone(completed[0].disc_alpha)
            else:
                self.assertAlmostEqual(completed[0].disc_alpha,12)
            self.assertIsNone(camera.disc_request)
            outer.assert_not_called()
            center.assert_not_called()

    # ***
    # 函数名字：test_config_and_preview_only_show_angle
    # 函数作用：验证配置无需圆盘原生依赖、非法几何参数拒绝，预览可直接绘制不含圆心的角度结果。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_config_and_preview_only_show_angle(self):
        cfg=load_config(ROOT/'projects/without_radar/config/board.json')
        self.assertEqual(cfg.data['disc_centering']['method'],'material_angle')
        self.assertEqual(cfg.validate(),[])
        cfg.data['disc_centering']['angle']['minimum_edge_px']=False
        self.assertIn('DISC_ANGLE_RANGE:minimum_edge_px',cfg.validate())
        image=np.zeros((360,640,3),np.uint8)
        result=MaterialAngleFinder({}).find(triangle(-7),(640,360),(640,360),1)
        draw_disc(image,result)
        self.assertTrue(image.any())
