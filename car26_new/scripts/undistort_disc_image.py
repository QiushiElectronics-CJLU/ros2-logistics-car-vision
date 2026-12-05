# Purpose: produce an offline lens-undistortion comparison using explicit calibration, without devices or inference.
import argparse
import json
from pathlib import Path
import sys

import cv2

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/car26_system'))
from car26.camera.lens import LensUndistorter


# ***
# 函数名字：main
# 函数作用：读取单张原始图和标定参数，输出同尺寸去畸变图及并排对照，便于本地检查镜头校正效果。
# 参数意义与范围：无；命令行必须指定原始图、标定JSON、匹配设备标识和两个未存在的输出路径。
# ***
def main():
    parser=argparse.ArgumentParser(description='Offline lens correction; no perspective transform or device access.')
    parser.add_argument('--image',type=Path,required=True)
    parser.add_argument('--calibration',type=Path,required=True)
    parser.add_argument('--device',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--comparison',type=Path,required=True)
    args=parser.parse_args()
    if args.output.resolve()==args.comparison.resolve() or args.output.exists() or args.comparison.exists():
        parser.error('output paths must be distinct and must not already exist')
    image=cv2.imread(str(args.image))
    if image is None:
        parser.error('input image cannot be read')
    corrector=LensUndistorter(args.calibration,args.device,(image.shape[1],image.shape[0]))
    corrected=corrector.apply(image)
    for path,result in ((args.output,corrected),(args.comparison,cv2.hconcat((image,corrected)))):
        path.parent.mkdir(parents=True,exist_ok=True)
        if not cv2.imwrite(str(path),result):
            raise RuntimeError('LENS_IMAGE_WRITE_FAILED:'+str(path))
    print(json.dumps(dict(output=str(args.output),comparison=str(args.comparison),size=list(corrector.size))))


if __name__=='__main__':
    main()
