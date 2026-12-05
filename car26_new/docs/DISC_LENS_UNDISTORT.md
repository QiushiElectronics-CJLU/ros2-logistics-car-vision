# 精定位单帧镜头去畸变（2026-11-27，仅本地）

用户确认只做镜头去畸变，不做俯视或透视变换。当前本地已接入可选链路：精定位指令→一张新的有效原始帧→镜头去畸变→同帧YOLO三物块→α。保持无100ms等待、一次测量和原0x61单角度6字节回复。

本项目现有参数只有ROI/地面映射及颜色配置，没有找到可直接使用的当前DCXIN物块镜头内参和畸变系数。因此无雷达配置默认`disc_centering.undistort.enabled=false`，`calibration_file=null`。本次没有连接板端、部署、启动设备或修改板端服务。

## 数据与行为

去畸变使用标准OpenCV针孔模型的真实camera_matrix和dist_coeffs。设备标识、标定尺寸必须与当前disc采集档位严格一致，不自动按比例缩放内参来猜测不同UVC采集视野。当前是640×360；镜头焦距、变焦和对焦状态也应与标定时一致。

使用initUndistortRectifyMap生成映射并缓存，remap在请求帧上执行，保留原图尺寸、原K矩阵和主点，不裁切、不拉伸、不作透视变换。边缘无有效来源的区域为黑色，不生成虚构内容。此方法校正镜头弯曲，不会把斜拍三角形变成正俯视图。

只在method=material_angle、block阶段且capture_profile=disc、帧采集时间晚于请求时执行。普通物块帧、二维码、标靶模式及未请求帧保持原链路；默认关闭时不会加载标定文件或生成映射。启用后文件缺失、错误设备、错误尺寸、不支持模型或参数非法会报错，不悄悄改用未经校正的角度。

α使用去畸变图中的三物块坐标。为保留其它协议含义，同帧常规0x71物块中心与0x72粗定位使用投影回原始图像坐标的结果；框是围绕投影中心构建的包围框，无法把去畸变检测框完整等同于原图YOLO检测框。此处只有一次YOLO推理。精定位预览使用校正图及其检测框，camera.disc.coordinates=undistorted、camera.disc_undistorted及disc_undistort_ms标明状态。

## 真实标定文件

格式示例位于assets/calibration/object_lens.example.json，里面的camera_matrix/dist_coeffs故意为null，不能作为真实标定启用。针孔模型支持OpenCV的4/5/8/12/14项畸变系数；常见五项顺序为k1、k2、p1、p2、k3。不接收鱼眼模型参数。

建议采集至少8张、最好更多覆盖画面不同位置、距离及倾角的清晰棋盘格原始图，采集分辨率和镜头状态应与精定位一致。以下只是后续使用示例，本次未对真实相机执行标定；内部角点列行和方格尺寸需按实际棋盘修改。

```powershell
python -X utf8 scripts/calibrate_object_lens.py --images artifacts/chessboard_images --columns 9 --rows 6 --square-size 0.02 --device /dev/v4l/by-id/usb-DCXIN_DCXIN_Camera_01.00.000-video-index0 --output assets/calibration/object_lens.json
```

工具只读取离线图像并输出JSON，保存总RMS、逐图重投影误差及拒绝图像列表，不打开相机、不自动启用配置、不覆盖已有文件。标定可成功不代表参数已适用于现场，需检查误差和实际校正图。

用真实标定参数和未叠加检测框的原始图生成对照：

```powershell
python -X utf8 scripts/undistort_disc_image.py --image artifacts/raw_frame.png --calibration assets/calibration/object_lens.json --device /dev/v4l/by-id/usb-DCXIN_DCXIN_Camera_01.00.000-video-index0 --output artifacts/corrected_frame.png --comparison artifacts/lens_comparison.png
```

确认数据有效后，无雷达配置的undistort可改为：

```json
{"enabled": true, "calibration_file": "../../../assets/calibration/object_lens.json"}
```

路径相对最终配置目录projects/without_radar/config解析。启用前执行文件检查，并确认disc尺寸匹配。映射及参数在相机实例内缓存，更换标定文件后需重新创建相机实例。

## 本地验证与交付

20项相关检查通过：零畸变恒等、映射缓存、错误设备/分辨率/模型/非法参数拒绝、先校正图再检测、人工已知α恢复、原图中心回投、单帧门控和原报文隔离；离线标定求解用人工不同姿态角点验证已知内参恢复。测试中的内参完全是人工模型，未当作本机真实参数保存。

全量回归仍有既有10处旧分辨率断言失败及16项环境跳过，无新增相关失败。证据、改前副本、语法检查和实际命令见artifacts/lens_undistort_20261127。没有执行板端验证，尚不能承诺实际画面改善或板端耗时。

未来部署需限定同步camera/lens.py、module.py、disc.py、无雷达配置及真实标定JSON，重新构建ROS2并核对安装源码；不需要修改C++库、模型或MCU协议。本轮保持本地，暂不部署。
