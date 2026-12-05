# SLAM 第一版（2026-11-05）

第一版已接通 Cartographer 2D 的扫描匹配、子图、位姿图和栅格地图。自有 C++ 前端负责车体回波过滤、单轴陀螺仪相对航向辅助、蓝区先验初始定位及三数值输出门控。当前在独立 WSL 仿真运行，不启动 RDK 或实机串口。

## 启动和初始位置

实际赛场条件见[实车观测与标定约束](../../docs/SLAM_FIELD_CONSTRAINTS.md)：二维码板摆放位置可在允许范围内变化，雷达伸出车体后的位姿待标定。当前固定板端点、CAD扫描高度与零角仍只是仿真参考，日常绝对定位门控保持关闭；本版尚未支持板位置范围联合估计或完整旋转外参，不能直接据此输出实车准确坐标。`../field_constraints.json`是要求记录，不是已接入的运行参数。

**2026-11-07最新可见性要求**：用户确认仿真恢复本车轮子回波。简化车体SLAM入口Auto改为Wheels，保留车体外观、尺寸、起点和雷达位置，四轮在GPU雷达中真实可见，其他简化车体仍保持测试可见性设置。`/scan_raw`和`/scan`保留轮子回波，自有前端按局部车体掩码过滤匹配的自体回波后交给SLAM。轮子的物理遮挡仍存在，不补造轮子背后的测量。显式`-BodyOcclusion Wheels`可选择此模式，Model恢复全部模型遮挡，Disabled保留为无遮挡对照。非SLAM/直接生成器仍默认Model；详细CAD的Auto使用Model，不支持从合并网格单独提取轮子。

默认雷达扫描高约17.619毫米。标靶区模型（底板/圆环/编号）最高10.2毫米，地面与印刷区域最高0.2毫米，均不与该水平扫描面相交；生成场景将这些低矮外观排除出雷达可见层，保留GUI和碰撞体，以避免GPU深度渲染把低矮区域/地面产生的伪回波写入地图。垂直扫描明确为一层、角度0。高度判断在模型生成时进行，不按地图坐标删除接收到的点，也不在视图里手工隐藏障碍。低于底板的诊断扫描仍保留底板雷达可见性，二维码板、圆柱障碍和转盘继续正常参与扫描。可见层依据[官方SDF定义](https://github.com/gazebosim/sdformat/blob/sdf14/sdf/1.10/lidar.sdf)。

早期Disabled对照曾验证两个圆柱6点/3点回波、两个标靶区域0点；入口`bash simulation/slam/verify_visibility.sh`仍显式运行此对照。最新轮子检查为`bash simulation/slam/verify_wheels.sh`，同时核对原始轮子回波、自体过滤与遮挡后的圆柱可见性。现有CAD预设下近处圆柱被轮子挡住，不能把无遮挡结果当作当前Wheels模式结果；待雷达伸出后的外参实测，再验证两个障碍是否同时可见。二维码板沿边移动范围尚未给定，不擅自随机化板位。

启动SLAM时还会自动打开 **SLAM 实时建图** 窗口：深色表示占据/障碍、白色为空闲、灰色为未知；蓝色箭头为显示位置与朝向，青色为最近最多3000个历史轨迹点（非回环后重新优化的完整轨迹）。支持滚轮/按钮缩放、拖动平移与“显示整场”，数据暂停时保留最后一帧并提示。

**2026-11-07场地显示修正**：固定2.4×2.4米场地分成5行×5列，共25格，每格0.48×0.48米；左下角为(0,0)，X向右、Y向上。网格用于场地显示，Cartographer的25毫米占据栅格分辨率保持原值。蓝色虚框标记两个启停区，橙色圈标记选定的仿真起点。

场景生成器另写`.view.json`，只交给地图窗口，用于把局部SLAM原点显示在所选蓝区的车体原点（不是雷达中心或蓝区中心），并把默认西向朝向一起转换。占据图、轨迹及车头箭头统一旋转和平移，视图固定按场地适配，不随建图范围增长而重分格。此时明确显示“仿真起点显示对齐，定位尚未确认”；仿真摆放预设不输入Cartographer或C++前端，也不解除下位机输出门控。`StartZone`与`StartClass`继续独立。

算法提供已确认比赛位姿后，窗口只使用时间戳完全相同的局部/比赛位姿计算新的显示变换，再整体对齐图像与轨迹；确认失效时恢复起点显示预设。状态过期时保留最近对齐并提示。诊断FixturePose不写蓝区预设，等待算法确认场地对齐后才叠加地图。重开窗口读取当前会话的`.view.json`，不会把重开时的小车位置当作新起点。

关闭地图窗口不会停止仿真，可双击上一层 `打开SLAM地图.cmd` 重开；关闭Gazebo会清理同次会话自动创建的地图窗口。手动重开的独立窗口由用户关闭。原纯场地入口不运行SLAM，不生成地图。桌面依赖为Ubuntu的 `python3-tk`、`python3-pil.imagetk`、`python3-numpy` 和中文字体 `fonts-wqy-microhei`。

双击上一层 `启动SLAM仿真.cmd`，或在 PowerShell 执行：

```powershell
& 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\start_lidar.ps1' -Slam
# 切换物理摆放区域；StartClass 是独立的下位机信息，不由摆放位置自动生成
& 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\start_lidar.ps1' -Slam -StartZone 2 -StartClass 2
```

两个默认摆放使用折叠的简化几何体，包围尺寸约 290×261×380 mm，完整投影放入 300×300 mm 蓝区，雷达相对车体位置保持原 CAD 元数据。折叠仅是几何近似，没有验证实物机构运动。

| 场景 | 车体原点 x/y（m） | 车体朝向 | 蓝区范围（m） |
| --- | --- | --- | --- |
| StartZone 1（默认） | 2.245 / 2.250 | 朝地图西，180° | [2.1,2.4]×[2.1,2.4] |
| StartZone 2 | 2.245 / 0.150 | 朝地图西，180° | [2.1,2.4]×[0,0.3] |

车体原点不是投影中心；雷达局部位置为 (0.105813562, -0.023209349, 0.017618526) m。西向朝向是可重复测试预设，未经实测，也不是赛题指定朝向。`StartZone` 仅用于生成场景，算法不读取它或生成场景的世界位姿。`StartClass` 默认 0，表示没有预先获得类别；算法先等待 1 秒仿真时间，未收到则保留两个蓝区搜索范围。运行时也可通过 `/car26/start_class` 的 Int8 0/1/2 输入起点类别，类别变化使已有场地对齐失效并重新确认。

原位置诊断使用 `-FixturePose -X ... -Y ... -YawDeg ...`；详细展开 CAD 必须增加 `-DetailedModel -FixturePose`。

## 数据与算法

```mermaid
flowchart LR
  L[Gazebo C1扫描] --> B[/scan]
  B --> F[C++前端：车体回波过滤]
  F --> C[Cartographer 2D]
  C --> M[/map 栅格地图]
  C --> P[局部扫描位姿]
  G[Gazebo单轴适配器：100 Hz] --> Y[相对Z转角辅助]
  P --> Y
  F --> I[蓝区先验与有限板段确认]
  Y --> O[场地坐标对齐与有效性门控]
  I --> O
  O --> X[x / y / yaw 三数值]
```

- C1 每圈 500 点、10 Hz，ROS 逆时针；`/scan` 坐标系统一为 `laser`。Model/Wheels模式由前端仅过滤与已知车体/轮子距离接近的自体回波；Disabled对照掩码各项才为null。`.robot.json` 仅包含雷达外参、射线数和车体遮挡距离，不包含世界位姿或障碍物位置。
- Gazebo 是整帧瞬时雷达，`/slam/scan` 将 `time_increment` 设为 0，避免错误逐点去畸变。实机适配时必须关闭 `instantaneous_sim_scan`，使用真实扫描时间与角度顺序；当前固定 500 点遮挡掩码不能直接处理实机变长扫描。
- Cartographer 使用 `slam_map` 局部地图，不依赖完整 IMU、不输入真实里程计。地图栅格 25 mm，最大使用距离 4 m。这些是第一版测试参数，未经实机调优；栅格大小不是定位精度。
- `GyroSample` 只含 Z 角度、Z 角速度和内部有效标记，单位 rad、rad/s。Gazebo IMU 在适配后丢弃其余通道，Z 角以上电值为零，不泄露地图绝对朝向。实机 HWT101 轴向、零位、帧类型、噪声和延迟仍待确认。
- 陀螺仪当前用于扫描位姿之后、最多 50 ms 的相对航向补充；没有推测平移，也尚未把单轴约束加入 Cartographer 匹配器或后端。这是航向辅助基线，不宣称已完成紧耦合激光惯性 SLAM。
- 初始化只接收至少 5 点的有限板段，检查长度、直线残差、两端顺序、蓝区范围及连续 8 帧一致性。部分线段、圆柱单目标、类别冲突或多解均不确认。板子的名义端点默认是场景参考值，只有现场几何已确认才允许开启 `anchor_geometry_confirmed`。

## 下位机三数值接口

`/car26/pose_xy_yaw` 使用 Vector3 作为仿真边界：`x=x（m）`、`y=y（m）`、`z=yaw（°）`，yaw 以地图 +X 为 0、从上方看逆时针为正，范围 [-180,180]。实际下位机字段名仍为 x/y/yaw；没有增加状态或置信度字段。物理串口分帧、单位换算和接收确认尚未接入，不修改现有业务协议。

置信度和状态仅出现在内部 `/slam/status`。每个新扫描位姿最多输出一包，最高约 10 Hz。坐标未初始化、位姿超过 0.35 秒、点云结构不足或没有最近 0.5 秒内的有效近距板观测时，三数值话题停止发布，不复发旧坐标冒充新测量。近距板上限暂设 1.2 m，属于待实测调整的保守测试门限，不是厂家保证的精度分界。

第一版运行中只用已关联且与预测一致的二维码板维持场地坐标输出。最近静态障碍物身份确认、同时观测 A/B 后的参考切换、人员剔除及重定位尚未实现；缺少这些证据时继续生成局部 SLAM 地图，但关闭场地三数值输出。之后接真实下位机时，接收端还必须有数据超时处理；本次没有修改下位机。

**2026-11-07已按用户纠正板子接地**：保持210 mm板高，将中心由200 mm降到105 mm，下沿为0，上沿210 mm；外观、碰撞及贴图整体移动，XY与朝向不变。雷达扫描高约17.6 mm，现可在高度上与板相交。此前“板下沿95 mm、扫描高度不相交”的限制已经解除；点数稀疏、自体遮挡、现场板位置与雷达外参仍需验证。接地修正不自动开启 `anchor_geometry_confirmed`，也不把出生坐标输入算法，完整初始定位仍受原门控约束。

## 构建、验证与进程

已在专用 WSL 安装 `ros-jazzy-cartographer-ros`。源码直接从当前 Windows 工程构建，构建与安装输出只写 Linux 的 `slam_build`、`slam_install`，与实机应用包分开。

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/build.sh
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_replay.sh
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_frontend.sh
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_gazebo.sh --gui
```

日常 ROS 域为 83；回放、Gazebo 验证、前端边界测试分别使用 85、86、87。脚本仅关闭自己创建的进程组，不停止其他会话。日志在 Linux `slam_runtime/`，测试证据在上一层 `evidence/slam-v1-*`。

`test_replay.py` 是独立房间运动扫描与 100 Hz 陀螺仪输入的真实 Cartographer 测试，真值只用于误差计算。`test_frontend.py` 则明确注入局部位姿桩，只验证初始化与三值接口门控，不能用其误差声称 SLAM 精度。`test_gazebo.py` 是真实场地静态蓝区场景检查，未验证运动中的比赛场地精度。

尚未加入仿真底盘驱动、统一的车体/雷达运动机构、回蓝区路线控制、实机噪声、动态人员和参考物重叠切换；后续运动测试必须先统一车体与雷达的运动模型。Cartographer 原生能力依据：[官方配置说明](https://google-cartographer-ros.readthedocs.io/en/latest/configuration.html)、[算法说明](https://google-cartographer-ros.readthedocs.io/en/latest/algo_walkthrough.html)。
