# Purpose: validate explicit object-lens calibration, undistort requested frames and preserve raw UART coordinates.
from dataclasses import replace
import json
from pathlib import Path

import numpy as np


# ***
# 函数名字：load_lens_calibration
# 函数作用：读取标准OpenCV针孔模型内参与畸变系数，严格绑定设备和采集分辨率。
# 参数意义与范围：path：UTF-8 JSON文件路径；device：当前相机配置设备字符串；size：当前采集正整数宽高。
# ***
def load_lens_calibration(path,device,size):
    data=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict) or type(data.get('version')) is not int or data['version']!=1 or data.get('model')!='opencv_pinhole':
        raise ValueError('LENS_CALIBRATION_MODEL')
    expected=data.get('image_size')
    if (not isinstance(expected,list) or len(expected)!=2
            or any(type(value) is not int or not 32<=value<=8192 for value in expected)
            or tuple(expected)!=tuple(size)):
        raise ValueError('LENS_CALIBRATION_SIZE')
    if not isinstance(data.get('device'),str) or data['device']!=device:
        raise ValueError('LENS_CALIBRATION_DEVICE')
    raw_matrix=data.get('camera_matrix')
    raw_coeffs=data.get('dist_coeffs')
    if (not isinstance(raw_matrix,list) or len(raw_matrix)!=3
            or any(not isinstance(row,list) or len(row)!=3 for row in raw_matrix)
            or not isinstance(raw_coeffs,list)
            or any(isinstance(value,bool) or not isinstance(value,(int,float))
                   for value in [value for row in raw_matrix for value in row]+raw_coeffs)):
        raise ValueError('LENS_CALIBRATION_NUMBERS')
    try:
        matrix=np.asarray(data['camera_matrix'],dtype=np.float64)
        coeffs=np.asarray(data['dist_coeffs'],dtype=np.float64)
    except (KeyError,TypeError,ValueError) as error:
        raise ValueError('LENS_CALIBRATION_NUMBERS') from error
    if (matrix.shape!=(3,3) or not np.isfinite(matrix).all() or matrix[0,0]<=0 or matrix[1,1]<=0
            or not np.allclose(matrix[2],[0,0,1],rtol=0,atol=1e-12)
            or abs(matrix[0,1])>1e-12 or abs(matrix[1,0])>1e-12
            or not 0<=matrix[0,2]<size[0] or not 0<=matrix[1,2]<size[1]
            or coeffs.ndim!=1 or coeffs.size not in (4,5,8,12,14) or not np.isfinite(coeffs).all()):
        raise ValueError('LENS_CALIBRATION_NUMBERS')
    return matrix,coeffs


# ***
# 函数名字：validate_undistortion
# 函数作用：检查精定位去畸变开关及真实标定文件，不启用时不加载参数或执行图像处理。
# 参数意义与范围：configuration：项目Configuration实例；check_files：布尔值，True要求外部参数文件存在。
# ***
def validate_undistortion(configuration,check_files):
    from .modes import object_capture_settings
    settings=configuration.data.get('disc_centering',{})
    options=settings.get('undistort',{'enabled':False})
    if not isinstance(options,dict) or type(options.get('enabled')) is not bool or set(options)-{'enabled','calibration_file'}:
        return ['INVALID_DISC_UNDISTORT_OPTIONS']
    if not options['enabled']:
        return []
    if settings.get('method')!='material_angle':
        return ['DISC_UNDISTORT_REQUIRES_MATERIAL_ANGLE']
    filename=options.get('calibration_file')
    if not isinstance(filename,str) or not filename:
        return ['DISC_LENS_FILE_REQUIRED']
    path=configuration.path(filename)
    if not path.is_file():
        return ['DISC_LENS_FILE_MISSING'] if check_files else []
    capture=object_capture_settings(configuration.data['cameras']['object'],'disc')
    try:
        load_lens_calibration(path,capture['device'],(capture['width'],capture['height']))
    except (ValueError,TypeError,OSError) as error:
        return ['DISC_LENS_INVALID:'+str(error)]
    return []


class LensUndistorter:
    # ***
    # 函数名字：__init__
    # 函数作用：加载当前设备和尺寸的真实标定参数，延迟创建可重复使用的OpenCV映射表。
    # 参数意义与范围：self：当前实例；path：标定JSON路径；device：对应相机设备字符串；size：当前正整数采集宽高。
    # ***
    def __init__(self,path,device,size):
        self.size=tuple(size)
        self.matrix,self.coeffs=load_lens_calibration(path,device,self.size)
        self.inverse=np.linalg.inv(self.matrix)
        self.maps=None

    # ***
    # 函数名字：apply
    # 函数作用：将原始帧去镜头畸变，保留原尺寸、内参和主点，不裁切、不作透视校正。
    # 参数意义与范围：self：当前实例；image：标定同尺寸的BGR uint8 H×W×3原始图像。
    # ***
    def apply(self,image):
        import cv2
        if (not isinstance(image,np.ndarray) or image.dtype!=np.uint8 or image.ndim!=3
                or image.shape[2]!=3 or (image.shape[1],image.shape[0])!=self.size):
            raise ValueError('LENS_FRAME_MISMATCH')
        if self.maps is None:
            self.maps=cv2.initUndistortRectifyMap(self.matrix,self.coeffs,None,self.matrix,self.size,cv2.CV_32FC1)
            if not all(np.isfinite(value).all() for value in self.maps):
                raise ValueError('LENS_MAP_INVALID')
        return cv2.remap(image,*self.maps,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)

    # ***
    # 函数名字：raw_detections
    # 函数作用：将去畸变图上的检测中心投影回原始坐标，以保持常规物块报文的原图像素语义。
    # 参数意义与范围：self：当前实例；detections：校正处理图Detection序列；size：处理图正整数宽高；返回同数量原图坐标Detection，框为围绕投影中心的包围框。
    # ***
    def raw_detections(self,detections,size):
        import cv2
        if len(size)!=2 or any(type(value) is not int or value<=0 for value in size):
            raise ValueError('LENS_DETECTION_SIZE')
        result=[]
        sx,sy=self.size[0]/size[0],self.size[1]/size[1]
        for detection in detections:
            cx,cy=(detection.x1+detection.x2)*.5,(detection.y1+detection.y2)*.5
            pixels=np.array([[cx,cy],[detection.x1,detection.y1],[detection.x2,detection.y1],
                             [detection.x2,detection.y2],[detection.x1,detection.y2]],dtype=np.float64)
            pixels*=np.array([sx,sy])
            rays=np.column_stack((pixels,np.ones(5)))@self.inverse.T
            projected,_=cv2.projectPoints(rays,np.zeros(3),np.zeros(3),self.matrix,self.coeffs)
            raw=projected.reshape(-1,2)/np.array([sx,sy])
            if not np.isfinite(raw).all() or np.max(np.abs(raw))>32767:
                raise ValueError('LENS_PROJECTION_INVALID')
            center=np.rint(raw[0]).astype(int)
            radius=np.maximum(1,np.ceil(np.max(np.abs(raw[1:]-center),axis=0)).astype(int))
            result.append(replace(detection,x1=int(center[0]-radius[0]),y1=int(center[1]-radius[1]),
                                  x2=int(center[0]+radius[0]),y2=int(center[1]+radius[1])))
        return tuple(result)
