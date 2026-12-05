# Purpose: calibrate the object lens from offline chessboard images without opening cameras or deploying files.
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


# ***
# 函数名字：calibrate
# 函数作用：从同尺寸的离线棋盘格图像估计针孔内参和五项畸变系数，并报告逐图重投影误差。
# 参数意义与范围：paths：至少8张有效图像路径；pattern：棋盘内部角点列行，均至少3；square_size：正方格边长，有限正数；device：待绑定的真实设备标识。
# ***
def calibrate(paths,pattern,square_size,device):
    if (len(pattern)!=2 or any(type(v) is not int or v<3 for v in pattern)
            or not np.isfinite(square_size) or square_size<=0 or not isinstance(device,str) or not device):
        raise ValueError('LENS_CALIBRATION_INPUT')
    grid=np.zeros((pattern[0]*pattern[1],3),np.float32)
    grid[:,:2]=np.mgrid[0:pattern[0],0:pattern[1]].T.reshape(-1,2)*square_size
    objects,images,used,rejected=[],[],[],[]
    size=None
    for path in paths:
        gray=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
        if gray is None:
            rejected.append(dict(file=str(path),reason='unreadable'))
            continue
        current=(gray.shape[1],gray.shape[0])
        if size is not None and current!=size:
            raise ValueError('LENS_CALIBRATION_MIXED_RESOLUTIONS')
        size=current
        found,corners=cv2.findChessboardCorners(gray,pattern,
            cv2.CALIB_CB_ADAPTIVE_THRESH|cv2.CALIB_CB_NORMALIZE_IMAGE)
        if not found:
            rejected.append(dict(file=str(path),reason='corners_not_found'))
            continue
        corners=cv2.cornerSubPix(gray,corners,(11,11),(-1,-1),
            (cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_MAX_ITER,30,.001))
        objects.append(grid.copy())
        images.append(corners)
        used.append(str(path))
    if len(images)<8:
        raise ValueError('LENS_CALIBRATION_NEEDS_8_VALID_IMAGES:'+str(len(images)))
    rms,matrix,coeffs,rotations,translations=cv2.calibrateCamera(objects,images,size,None,None)
    if not np.isfinite(rms) or not np.isfinite(matrix).all() or not np.isfinite(coeffs).all():
        raise ValueError('LENS_CALIBRATION_FIT_INVALID')
    errors=[]
    for obj,points,rvec,tvec in zip(objects,images,rotations,translations):
        projected,_=cv2.projectPoints(obj,rvec,tvec,matrix,coeffs)
        errors.append(float(np.sqrt(np.mean(np.sum((points-projected)**2,axis=2)))))
    return dict(version=1,model='opencv_pinhole',device=device,image_size=list(size),
                camera_matrix=matrix.tolist(),dist_coeffs=coeffs.ravel().tolist(),
                calibration_rms_px=float(rms),per_image_rms_px=errors,used_images=used,rejected_images=rejected,
                pattern=list(pattern),square_size=square_size)


# ***
# 函数名字：main
# 函数作用：解析离线棋盘格标定参数并保存可人工检查的JSON，不打开设备或修改运行配置。
# 参数意义与范围：无；命令行提供图像目录、内部角点列行、方格尺寸、设备名与输出路径。
# ***
def main():
    parser=argparse.ArgumentParser(description='Offline object-lens calibration; no device access.')
    parser.add_argument('--images',type=Path,required=True)
    parser.add_argument('--columns',type=int,required=True)
    parser.add_argument('--rows',type=int,required=True)
    parser.add_argument('--square-size',type=float,required=True)
    parser.add_argument('--device',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not args.images.is_dir():
        parser.error('--images must be an existing directory')
    paths=sorted(path for path in args.images.iterdir() if path.suffix.lower() in ('.jpg','.jpeg','.png','.bmp','.tif','.tiff'))
    if args.output.exists():
        parser.error('--output already exists; choose a new file')
    result=calibrate(paths,(args.columns,args.rows),args.square_size,args.device)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(output=str(args.output),valid_images=len(result['used_images']),rms_px=result['calibration_rms_px'])))


if __name__=='__main__':
    main()
