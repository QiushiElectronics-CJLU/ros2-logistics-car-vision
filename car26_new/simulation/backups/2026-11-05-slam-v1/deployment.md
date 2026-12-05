# 构建与交付

## 当前交付与依赖

新项目为一个 `ament_python` 包 `car26_system`，内含四个功能模块；可直接以 `python3 -m car26` 启动，也可使用 ROS2 包入口。现有板端权威是 `/root/Monthwu/car26_ws`，TROS 环境是 `/opt/tros/humble/setup.bash`。本次没有确定新项目板端安装路径或覆盖旧项目。

板端需 Python 3、numpy、OpenCV（含 V4L2 与 QRCodeDetector）、pyserial 和 RDK X5 BPU Python `hobot_dnn.pyeasy_dnn`。pyzbar 与 zbar 是二维码可选回退；模型和标定文件位于项目的 assets，不由 ROS 包安装自动搬运。BPU API 使用板端平台包，不从 PyPI 安装同名替代。

直接入口不要求 source TROS；可选 ROS2 build/launch 必须 source TROS 及新项目 install 环境。不再依赖 `hobot_usb_cam`、`ai_msgs` 或旧 `obj_detect`/`qrc_skandier` 包。

## 脚本登记

| 脚本/入口 | 用途 | 状态与参数 |
| --- | --- | --- |
| `scripts/start.sh` | 直接启动一个新应用 | 本地已编写；参数为配置路径、work/debug；默认 system.json/work；exec 保留信号传递 |
| `scripts/build.sh` | TROS 下构建唯一包 | 本地已编写；`colcon build --packages-select car26_system`；未在板端执行 |
| `scripts/check.ps1` | 本地编译及人工数据 unittest | 用户已授权纯算法测试，已执行；不打开设备 |
| `car26` / `python3 -m car26` | 同一 CLI | 必填 `--config`；可选 `--mode work|debug`、`--check`、`--check-files` |
| `launch/car26.launch.py` | 可选 ROS2 启动包装 | 必填 `config:=绝对路径`，`mode:=work` 默认；仅一个 ExecuteProcess |
| `simulation/setup_environment.sh` | 独立WSL Ubuntu 24.04安装环境 | root执行，仅仿真发行版 |
| `simulation/build.sh` | Linux内同步、构建和检查上游场地包 | sim执行，参数为本地仓库的Linux路径 |
| `simulation/start.ps1` | Windows启动Gazebo场地 | 默认软件渲染；可选Layout、SoftwareRender、HardwareRender（排障） |
| `simulation/start_lidar.ps1` / `simulation/start_lidar.sh` | 默认显示简化整车、模拟雷达与单向ROS扫描桥接 | 默认软件渲染；-DetailedModel为原CAD，-FixedLidar为无车；不启动实机应用 |
| `simulation/check_lidar.py` | 有界仿真扫描链路检查 | world、output；可选gui；只清理本次进程 |
| `simulation/create_lidar_world.py` | 根据实机配置生成C1仿真覆盖场景 | world、output；可选测试位姿、system-config、noise-stddev；保留上游资源 |
| `simulation/c1_scan_bridge.py` | 补充C1标称扫描时序 | world；/scan_raw → /scan；由仿真入口管理 |
| `simulation/test_c1_adapter.py` | C1角度、无效点和分包协议回归检查 | Python unittest；不打开设备 |
| `simulation/verify.sh` | 图形、SDF与扫描链路检查入口 | sim执行；可选--gui |
| `simulation/启动雷达仿真.cmd` | 原常用入口，现默认显示整车与雷达 | 转交start_lidar.ps1 -CarModel；可用-FixedLidar回退 |
| `simulation/启动整车仿真.cmd` | Windows双击预览轻量整车和近似自体遮挡 | 转交start_lidar.ps1 -CarModel；静态姿态，光心/零角未标定 |
| `simulation/create_car_world.py` | 生成整车覆盖场景和自体遮挡真值 | world、output；geometry默认simple，可选cad；x/y保持雷达世界坐标 |
| `simulation/simple_car.py` | 定义四轮、车板、机械手等16个几何物体及扫描平面截面 | 读取CAD位置元数据；无STL、驱动或陀螺仪数据 |
| `simulation/cad/inspect_solidworks.py` | Windows只读审计CAD副本并导出原生STL | source、output；需要本机SolidWorks和pywin32；恢复导出偏好，不保存原装配 |
| `simulation/cad/prepare_car.py` | 生成接地网格、雷达位置和扫描平面线段 | 读取已审计原生STL与cad/alignment.json；光心偏移仍为假设 |
| `simulation/cad/preview_model.py` | 导入模型的三视图与尺寸检查 | 基于原生STL生成cad_views.png、geometry_summary.json |

没有新增 systemd、自启安装或独立停止脚本。应用以前台 SIGINT/SIGTERM 关闭其持有设备。不会自动停止旧项目；新旧应用不能同时持有相同设备。

## 本地检查

```powershell
& 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\scripts\check.ps1'
Set-Location 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\src\car26_system'
python setup.py build --build-base '..\..\artifacts\package_build'
```

Windows 缺少 TROS/colcon，不能声称完成 ROS2 ARM64 构建。setuptools 构建和人工测试的结果见 VALIDATION.md。

## 经确认后才执行的板端交付步骤

1. SSH 只读确认 hostname 为 `RDKx5-Monthwu-01`、目录和当前代码状态，重新核对 authority docs。确认新项目实际目标目录以及设备参数。
2. 向用户展示具体同步清单、目标目录、备份位置和哈希；按 database.md 获得板端写入确认。优先独立目录，不在未知状态下覆盖现有 `/root/Monthwu/car26_ws`。
3. 备份需要替换的文件，传输源码、config、assets、docs；核对 SHA256。不传输 Windows 构建产物或 __pycache__。
4. 在已确认的新工作区 `source /opt/tros/humble/setup.bash` 后执行 `bash scripts/build.sh`，检查包入口、HMI 页面、launch 安装完整。
5. 用户填写新设备、图像参数、外参和地图；运行 `--check` / `--check-files`。路径存在不等于端口可用，不能用空参数先启动猜测设备。
6. 启停旧链路、新链路需分别按 database.md 阶段 4 确认。硬件验证由用户执行；此阶段没有自动安装服务或开机自启。

板端启动示例（仅在上述步骤完成后）：

```bash
bash scripts/start.sh /实际新项目目录/config/system.json work
# 或，构建并 source 新 install 后：
ros2 launch car26_system car26.launch.py config:=/实际新项目目录/config/system.json mode:=debug
```

## 硬件验收材料

用户记录：模型输入/六输出布局与实际结果；两路相机尺寸、实际帧率、颜色与过滤效果；QR 原文四帧和实际 MCU 接收；三次 shot/ack/map 时序与起点标定；物块/标靶像素坐标；C1 型号、健康、扫描频率、点数、安装与地图匹配；HMI 连接和设备断开；SIGINT/SIGTERM 资源释放；相同输入 work/debug 结果及性能开销。

相机 read、模型推理、处理、UART、MCU 和机构动作时间分开记录，不能用 processing_ms 代替实际采集延迟或运动效果。C1 安装、电源、预热按 RPLIDAR_C1_REFERENCE.md 核对。

依赖实现参考：[pyserial 官方 API](https://pyserial.readthedocs.io/en/stable/pyserial_api.html)、[D-Robotics pyeasy_dnn 文档](https://d-robotics.github.io/rdk_doc/Basic_Application/multi_media_sp_dev_api/RDK_X3/pydev_multimedia_api_x3/object_pyeasy_dnn/)、[RDK X5 模型应用说明](https://d-robotics.github.io/rdk_doc/en/Algorithm_Application/model_zoo/rdk_x5_guide/)。平台兼容性须以实际板端版本及构建结果为准。
