# 雷达算法仿真环境

目标：在 Windows 的独立 WSL2 环境中生成与项目RPLIDAR C1配置一致的雷达扫描。当前已接入 `car26_new` 的Standard协议解析和聚类进行固定场景检查；完整地图匹配和识别效果评估待后续完成。

## 目录与环境

- 本地源码：`gongchuang-gazebo-field-2027/`，上游 main 的浅克隆。
- 上游：https://github.com/cjh1230/gongchuang-gazebo-field-2027
- 本次版本：`4f842ef396c8c3564acff2f9b0b8b6f0018c1558`（v0.5.0）。
- WSL发行版：`Gongchuang-Sim`，Ubuntu 24.04；磁盘在本目录 `.wsl/Gongchuang-Sim/`。
- Linux构建工作区：`/home/sim/gongchuang_gazebo_ws`，用户 `sim`。
- ROS 2 Jazzy / Gazebo Harmonic；本目录安装脚本使用清华镜像与发行方签名密钥。
- 原有 Ubuntu-22.04 / ROS Humble 保持独立。这里不连接RDK、真实相机、串口或雷达。

源码与Linux构建副本分开：修改Windows源码后，重新运行 `build.sh` 同步并构建。脚本不删除Linux副本中的旧文件；如删除或重命名源码，需核对旧文件残留。

## 使用

用户提供的SolidWorks整车已导入。现在双击 `启动雷达仿真.cmd` 或 `启动整车仿真.cmd`，以及直接运行 `start_lidar.ps1`，默认都显示整车、C1和车体遮挡。这是静态装配姿态，不包含驱动、机构运动或动力学。仅固定雷达的旧测试模式可用 `start_lidar.ps1 -FixedLidar` 显式选择。

模型来源、坐标、安装假设及运行证据见 `cad/README.md`。用户已确认雷达倒装和车头方向。光学中心与零角尚未标定：整车预览暂把CAD窗口带中点作为光心，约17.6 mm离地；这不是实测安装高度，也不修改 `config/system.json` 的实机外参。整车模式的X/Y仍指雷达世界位置，车体原点据此计算。

可直接双击本目录的 `启动雷达仿真.cmd`。首次构建完成后使用。

在PowerShell运行（路径均为本项目当前路径）：

```powershell
# 仅场地
& 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\start.ps1'
# 整车 + 雷达 + ROS /scan（默认）
& 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\start_lidar.ps1'
# 可调整测试安装位置；不是实际C1标定值
& 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\start_lidar.ps1' -FixedLidar -X 0.3 -Y 1.2 -Height 0.05 -YawDeg 0
```

关闭Gazebo窗口结束会话；固定雷达入口同时清理自己创建的桥接进程。默认使用软件渲染，原有 `-SoftwareRender` 参数仍兼容。

用户再次启动时，D3D12模式出现显卡设备移除与OpenGL上下文创建失败，因此默认改为llvmpipe软件渲染。仅对本次进程设置，不修改全局图形设置。`graphics.sh`保存Linux侧的选择方式。`-HardwareRender`保留为显卡排障入口，目前不作为稳定模式；不能与 `-SoftwareRender` 同用。软件渲染可能降低运行速度，需区分仿真时间频率和实际处理速度。

软件渲染变量依据：[Mesa官方环境变量说明](https://docs.mesa3d.org/envvars.html#libgl-environment-variables)。本机已完成30秒和45秒两轮软件渲染检查，并保存了实际场景图。

固定雷达已按项目的RPLIDAR C1同步。`c1_profile.py`读取 `../config/system.json` 的频率、量程、质量过滤和聚类参数，再结合[思岚C1官方规格](https://www.slamtec.com/cn/c1/spec)生成场景，不修改实机配置。

| 项目 | 当前仿真值与约定 |
| --- | --- |
| 扫描模式 | Standard；项目串口配置460800波特率，仅记录，不模拟串口设备 |
| 采样与旋转 | 5000点/秒；配置10 Hz，每圈500点，约0.72°，不重复首尾射线 |
| 量程 | 0.05～12 m；厂家黑色10%反射率目标6 m限制仅记录，未模拟材质回波 |
| 测距分辨力 | SDF声明15 mm；实际GPU几何返回不保证按15 mm量化 |
| 测距精度 | 厂家±30 mm作为规格记录；默认理想无噪声，不能当作实机精度 |
| 扫描时序 | `/scan`标称scan_time=0.1 s，time_increment=0.0002 s |
| 角度约定 | ROS扫描保留逆时针；接入项目解析器前转为C1顺时针，车体X前、Y左 |

每圈点数按 `round(5000 / frequency_hz)`生成；实际电机转速波动、点数变化和扫描运动畸变尚未模拟。Gazebo整帧瞬时采样，补充的ROS时间字段只是标称时序，不能用于验证逐点去畸变。Standard线协议距离单位0.25 mm与厂家15 mm测距分辨力是不同概念。

固定雷达模式仍保留50 mm测试高度，目的是让扫描平面穿过100 mm高圆柱。整车预览另使用上述CAD推导的暂定扫描平面。项目 `extrinsic_calibrated=false` 保持原值。可通过固定雷达生成器 `--noise-stddev`添加假设高斯噪声，但该值不是厂家精度的直接换算。

`create_lidar_world.py`读取上游场景，另写Linux工作区的 `lidar_test.sdf` 与 `lidar_test.truth.json`，不修改上游。坐标沿用左下原点、X右、Y上。真值文件记录完整C1参数、限制和测试位姿，只用于评估。

固定雷达会话使用 `GZ_PARTITION=gongchuang_lidar_development`、`ROS_DOMAIN_ID=83` 和本机ROS发现范围。数据路径为Gazebo → 单向桥接 `/scan_raw` → `c1_scan_bridge.py`补充标称时序 → `sensor_msgs/msg/LaserScan` 类型的 `/scan`。关闭会话会清理这两个辅助进程。普通场地入口没有雷达。

有界验证使用独立Gazebo分区和ROS域84，避免混入日常域83的数据。`GC_CAR_MODEL=1`使 `verify.sh`增加整车与独立扫描平面遮挡检查。

## 安装与构建入口

`setup_environment.sh`由root执行，仅用于这个Ubuntu 24.04发行版；安装依赖并创建sim用户。`build.sh`由sim执行，参数是Windows源码仓库对应的Linux绝对路径：

```powershell
wsl -d Gongchuang-Sim -u root -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/setup_environment.sh
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/build.sh /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/gongchuang-gazebo-field-2027
```

镜像SHA256：`bb415d824822c4b878125729af451a5d18fb13d1cf5cbed9a7393ad64ac6039e`，与Ubuntu官方HTTPS发布的SHA256SUMS一致。

GitHub主站直连失败时，本仓库的本地Git配置使用同一官方域名的尾点形式及Host头，并保留HTTPS证书校验；未改全局Git设置。原始origin仍记录标准GitHub网址。`git config --local --get-regexp '^(url|http)\.'`可以查看本仓库的兼容配置。

## 验证边界

上游几何/地图测试与固定雷达检查分别记录。`check_lidar.py`启动有限时长的Gazebo、桥接和时序节点，要求至少收到20帧扫描，核对500点、角间隔、标称时序和朝向中央圆柱的距离约0.875 m。随后将扫描编码为C1 Standard节点，调用项目原有 `StandardParser` 和 `cluster_points`，检查该圆柱被聚类识别。质量值15为合成测试值，不代表真实回波质量。检查后结束自己创建的进程。该固定场景检查不证明完整定位、地图匹配或实机效果。

检查结果见 `VALIDATION.md`；首次安装命令见 `COMMANDS.md`，图形故障修复命令见 `COMMANDS-GRAPHICS-FIX.md`，本次C1同步命令见 `COMMANDS-C1-SYNC.md`。

上游场地构建历史：32项单元测试、2项CTest通过。当前C1同步的运行结果、算法检查边界以 `VALIDATION.md` 最新记录为准。
