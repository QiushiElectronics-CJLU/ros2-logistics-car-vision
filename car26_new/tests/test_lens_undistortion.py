# Purpose: verify calibrated image-first correction, single-frame gating and unchanged raw-coordinate UART semantics.
import json
import math
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock,patch

import cv2
import numpy as np

from car26.camera.lens import LensUndistorter,load_lens_calibration,validate_undistortion
from car26.camera.material_angle import MaterialAngleFinder
from car26.camera.module import CameraModule
from car26.config import load_config
from car26.telemetry import Telemetry
from car26.types import Detection

ROOT=Path(__file__).resolve().parents[1]
DEVICE='/dev/v4l/by-id/usb-DCXIN_DCXIN_Camera_01.00.000-video-index0'


# ***
# 函数名字：calibration
# 函数作用：生成明确仅供测试的已知针孔与畸变参数，不作为现场真实标定文件。
# 参数意义与范围：zero：布尔值，True代表无镜头畸变；返回640×360人工相机模型。
# ***
def calibration(zero=False):
    return dict(version=1,model='opencv_pinhole',device=DEVICE,image_size=[640,360],
                camera_matrix=[[260.,0,320.],[0,260.,180.],[0,0,1]],
                dist_coeffs=[0.,0.,0.,0.,0.] if zero else [-.35,.08,.001,-.001,0.])


# ***
# 函数名字：scene
# 函数作用：用已知镜头模型生成畸变画面，供去畸变后的三物块角度与真实人工角度对照。
# 参数意义与范围：data：calibration返回的人工模型；返回理想图、畸变图及已知α。
# ***
def scene(data):
    ideal=np.zeros((360,640,3),np.uint8)
    for point,color in (((70,80),(0,0,255)),((370,120),(0,255,0)),((260,300),(255,0,0))):
        cv2.circle(ideal,point,16,color,-1)
    matrix=np.asarray(data['camera_matrix'],np.float64)
    coeffs=np.asarray(data['dist_coeffs'],np.float64)
    x,y=np.meshgrid(np.arange(640),np.arange(360))
    pixels=np.stack((x,y),axis=-1).astype(np.float64).reshape(-1,1,2)
    undistorted=cv2.undistortPoints(pixels,matrix,coeffs,P=matrix).reshape(360,640,2)
    distorted=cv2.remap(ideal,undistorted[:,:,0].astype(np.float32),undistorted[:,:,1].astype(np.float32),cv2.INTER_LINEAR)
    return ideal,distorted,math.degrees(math.atan2(40,300))


# ***
# 函数名字：detections
# 函数作用：用人工图上三个纯色物块中心模拟检测器，单独验证镜头几何而不依赖BPU。
# 参数意义与范围：image：包含三色圆点的BGR uint8测试图；返回满足既有面积过滤规则的Detection序列。
# ***
def detections(image):
    values=[]
    for channel,label in ((2,'redblock'),(1,'greenblock'),(0,'darkblueblock')):
        mask=(image[:,:,channel]>180)&(image.sum(axis=2)<320)
        y,x=np.nonzero(mask)
        if not len(x):
            continue
        cx,cy=float(x.mean()),float(y.mean())
        values.append(Detection(label,.95,cx-25,cy-25,cx+25,cy+25))
    return tuple(values)


class LensUndistortionTests(unittest.TestCase):
    # ***
    # 函数名字：test_identity_and_map_cache_and_size_guard
    # 函数作用：验证零畸变不改变图像，映射表重复使用，并拒绝不同采集尺寸或错误图像类型。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_identity_and_map_cache_and_size_guard(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'artifacts') as directory:
            path=Path(directory)/'lens.json'
            path.write_text(json.dumps(calibration(True)),encoding='utf-8')
            lens=LensUndistorter(path,DEVICE,(640,360))
            image=np.random.default_rng(27).integers(0,256,(360,640,3),np.uint8)
            np.testing.assert_array_equal(lens.apply(image),image)
            maps=lens.maps
            lens.apply(image)
            self.assertIs(lens.maps,maps)
            for bad in (None,image[:100],image.astype(np.float32),image[:,:,0]):
                with self.assertRaises(ValueError):
                    lens.apply(bad)

    # ***
    # 函数名字：test_image_first_correction_recovers_known_angle
    # 函数作用：在已知畸变模型下验证先去畸变图再检测可恢复人工真实α，常规检测中心可回到原图。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_image_first_correction_recovers_known_angle(self):
        data=calibration()
        ideal,raw,expected=scene(data)
        with tempfile.TemporaryDirectory(dir=ROOT/'artifacts') as directory:
            path=Path(directory)/'lens.json'
            path.write_text(json.dumps(data),encoding='utf-8')
            lens=LensUndistorter(path,DEVICE,(640,360))
            corrected=lens.apply(raw)
            finder=MaterialAngleFinder({})
            raw_angle=finder.find(detections(raw),(640,360),(640,360),1)['alpha']
            good=finder.find(detections(corrected),(640,360),(640,360),1)['alpha']
            self.assertGreater(abs(raw_angle-expected),2)
            self.assertLess(abs(good-expected),.5)
            self.assertEqual(corrected.shape,ideal.shape)
            restored=lens.raw_detections(detections(corrected),(640,360))
            for actual,original in zip(restored,detections(raw)):
                self.assertLess(math.dist(actual.center,original.center),2)

    # ***
    # 函数名字：test_wrong_model_device_resolution_and_numbers_are_rejected
    # 函数作用：拒绝其它相机、其它采集尺寸、鱼眼模型、非有限参数和示例占位，避免假参数被启用。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_wrong_model_device_resolution_and_numbers_are_rejected(self):
        mutations=[('device','another-camera'),('image_size',[1280,720]),('model','fisheye'),
                   ('version',True),('camera_matrix',None),('dist_coeffs',[float('nan')]*5),
                   ('dist_coeffs',[False]*5),('camera_matrix',[[0,0,320],[0,260,180],[0,0,1]])]
        with tempfile.TemporaryDirectory(dir=ROOT/'artifacts') as directory:
            path=Path(directory)/'lens.json'
            for key,value in mutations:
                data=calibration()
                data[key]=value
                path.write_text(json.dumps(data),encoding='utf-8')
                with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                    load_lens_calibration(path,DEVICE,(640,360))
        with self.assertRaises(ValueError):
            load_lens_calibration(ROOT/'assets/calibration/object_lens.example.json',DEVICE,(640,360))

    # ***
    # 函数名字：test_disabled_gate_and_configuration_checks
    # 函数作用：验证默认关闭及未请求时不触发校正；启用后参数文件、模式和绑定尺寸必须有效。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_disabled_gate_and_configuration_checks(self):
        cfg=load_config(ROOT/'projects/without_radar/config/board.json')
        self.assertFalse(cfg.data['disc_centering']['undistort']['enabled'])
        module=CameraModule(cfg,Telemetry())
        image=np.zeros((360,640,3),np.uint8)
        with patch('car26.camera.module.LensUndistorter') as constructor:
            self.assertIs(module._prepare_disc_frame(image,1)[0],image)
            constructor.assert_not_called()
            cfg.data['disc_centering']['undistort']['enabled']=True
            self.assertIs(module._prepare_disc_frame(image,2)[0],image)
            constructor.assert_not_called()
        self.assertIn('DISC_LENS_FILE_REQUIRED',validate_undistortion(cfg,True))
        cfg.data['disc_centering']['undistort']['calibration_file']='missing_lens.json'
        self.assertIn('DISC_LENS_FILE_MISSING',validate_undistortion(cfg,True))
        cfg.data['disc_centering']['method']='outer_edge'
        self.assertIn('DISC_UNDISTORT_REQUIRES_MATERIAL_ANGLE',cfg.validate())

    # ***
    # 函数名字：test_formal_request_corrects_exactly_one_frame_before_detection
    # 函数作用：通过正式相机循环验证唯一请求帧先校正再检测，α用校正图而其它物块中心映射回原图。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_formal_request_corrects_exactly_one_frame_before_detection(self):
        data=calibration()
        _,raw,expected=scene(data)
        with tempfile.TemporaryDirectory(dir=ROOT/'artifacts') as directory:
            path=Path(directory)/'lens.json'
            path.write_text(json.dumps(data),encoding='utf-8')
            cfg=load_config(ROOT/'projects/without_radar/config/board.json')
            cfg.data['disc_centering']['undistort']=dict(enabled=True,calibration_file=str(path))
            cfg.data['target_focus']['enabled']=False
            cfg.data['hmi']['enabled']=False
            cfg.data['recording']['enabled']=False
            cfg.data['cameras']['object']['uvc_controls']={}
            self.assertEqual(cfg.validate(),[])
            module=CameraModule(cfg,Telemetry())
            cap,detector=Mock(),Mock()
            count=0
            completed=[]
            detected_images=[]

            # ***
            # 函数名字：read_frame
            # 函数作用：第一帧中登记请求，第二帧作为唯一精定位图，第三帧取出结果，第四帧结束。
            # 参数意义与范围：无。
            # ***
            def read_frame():
                nonlocal count
                count+=1
                if count==1:
                    self.assertTrue(module.request_disc())
                if count==3:
                    completed.append(module.result())
                if count==4:
                    module.stop_event.set()
                return True,raw.copy()

            # ***
            # 函数名字：detect
            # 函数作用：记录送入YOLO的实际图像，并用人工颜色中心模拟三物块输出。
            # 参数意义与范围：image：当前640×360 BGR测试图。
            # ***
            def detect(image):
                detected_images.append(image.copy())
                return detections(image)

            cap.read.side_effect=read_frame
            detector.detect.side_effect=detect
            with patch.object(module,'_open_capture',return_value=cap),patch.object(module,'_stream_controls'), \
                 patch('car26.camera.module.BpuDetector',return_value=detector), \
                 patch.object(LensUndistorter,'apply',autospec=True,side_effect=LensUndistorter.apply) as apply:
                module._capture('object')
            self.assertIsNone(module.error)
            self.assertEqual(apply.call_count,1)
            self.assertEqual(detector.detect.call_count,4)
            self.assertEqual(module.disc_processed_frames,1)
            np.testing.assert_array_equal(detected_images[0],raw)
            self.assertFalse(np.array_equal(detected_images[1],raw))
            np.testing.assert_array_equal(detected_images[2],raw)
            self.assertLess(abs(completed[0].disc_alpha-expected),.5)
            self.assertIsNone(completed[0].disc_delta)
            for actual,original in zip(completed[0].detections,detections(raw)):
                self.assertLess(math.dist(actual.center,original.center),2)

    # ***
    # 函数名字：test_offline_calibration_rejects_insufficient_and_mixed_images
    # 函数作用：验证离线标定工具不能在缺少角点或混合采集尺寸时生成貌似有效的参数。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_offline_calibration_rejects_insufficient_and_mixed_images(self):
        calibrate=runpy.run_path(str(ROOT/'scripts/calibrate_object_lens.py'))['calibrate']
        with self.assertRaisesRegex(ValueError,'NEEDS_8_VALID_IMAGES'):
            calibrate([], (6,5),.02,DEVICE)
        with patch('cv2.imread',side_effect=[np.zeros((360,640),np.uint8),np.zeros((480,640),np.uint8)]), \
             patch('cv2.findChessboardCorners',return_value=(False,None)):
            with self.assertRaisesRegex(ValueError,'MIXED_RESOLUTIONS'):
                calibrate(['one.png','two.png'],(6,5),.02,DEVICE)

    # ***
    # 函数名字：test_offline_calibration_recovers_known_intrinsics
    # 函数作用：用不同姿态下的人工棋盘角点验证真实OpenCV标定求解能恢复已知内参，而不生成现场假参数。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_offline_calibration_recovers_known_intrinsics(self):
        calibrate=runpy.run_path(str(ROOT/'scripts/calibrate_object_lens.py'))['calibrate']
        grid=np.zeros((30,3),np.float32)
        grid[:,:2]=np.mgrid[0:6,0:5].T.reshape(-1,2)*.02
        matrix=np.array([[420.,0,320.],[0,430.,180.],[0,0,1.]])
        coeffs=np.array([-.1,.02,.001,-.002,.005])
        corner_sets=[]
        for index in range(10):
            rotation=np.array([-.3+.07*index,.2-.05*index,-.1+.03*index])
            translation=np.array([-.08+.01*index,-.05+.005*index,.35+.025*index])
            points,_=cv2.projectPoints(grid,rotation,translation,matrix,coeffs)
            corner_sets.append((True,points.astype(np.float32)))

        # ***
        # 函数名字：keep_corners
        # 函数作用：保留人工已知角点，避免此标定求解测试混入棋盘图像生成误差。
        # 参数意义与范围：gray：测试灰度图；points：人工角点；window、zero、criteria：OpenCV亚像素接口参数，本测试不修改。
        # ***
        def keep_corners(gray,points,window,zero,criteria):
            return points

        with patch('cv2.imread',return_value=np.zeros((360,640),np.uint8)), \
             patch('cv2.findChessboardCorners',side_effect=corner_sets), \
             patch('cv2.cornerSubPix',side_effect=keep_corners):
            result=calibrate([str(i)+'.png' for i in range(10)],(6,5),.02,DEVICE)
        self.assertEqual(len(result['used_images']),10)
        self.assertLess(result['calibration_rms_px'],.001)
        np.testing.assert_allclose(result['camera_matrix'],matrix,atol=.1,rtol=0)
