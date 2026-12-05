# 仿真环境验证

## 几何车体轻量化（2026-11-04，最新）

常用入口默认车体改为16个原生几何物体，包括4个圆柱轮子、双层车板、简化支架/机械手、雷达外壳和陀螺仪参考外壳。已检查生成SDF内整车的mesh数量为0、轮子数量为4；原车体490,252面网格仅通过 `-DetailedModel` 选择。此处“无网格”指没有导入STL，不代表渲染几何物体无需三角化。雷达位置数组和零角与原CAD元数据完全一致；光学中心与零角仍未实测。简化轮子和车体遮挡不保持原CAD的精确轮廓。

8项协议、方向与几何测试通过，包含轮子在不同扫描高度的截面、雷达外壳排除及其他车体遮挡。PowerShell/Bash语法与SDF检查通过。第一次GUI检查30.81秒收到217帧；最终版本GUI检查30.62秒收到225帧，每帧500点。正前方圆柱0.8761305 m，原项目Standard解析器丢弃0字节、聚类通过。独立简化截面预计161条自体遮挡射线，其中157条与Gazebo相差不超过15 mm，一致率97.52%；此为几何检查，不是SLAM或实机精度。

最终检查首次至末次扫描的墙钟间隔27.47秒，实际接收约8.15帧/秒；扫描时间推进/墙钟时间比约0.815。仿真时间频率仍约10.0009 Hz。整场景继续使用llvmpipe软件渲染，轻量化没有证明完全实时，也没有严格同条件的CAD/简化版性能对照，不能宣称加速倍数。后续SLAM需分别记录算法耗时和仿真运行速度。

证据：`evidence/simple-car-final/check_world.sdf`、同目录truth及 `lidar/result.json`、`scan.json`、`scene.png`。有界检查后无测试节点残留；验证场景已分离到证据目录，不再覆盖日常交互场景。随后用默认Windows入口打开简化车体供用户查看。源文件备份在 `backups/2026-11-04-simple-car/`，原CAD资产保留。实际命令与失败尝试见 `COMMANDS-SIMPLE-CAR.md`。

当前模型仍静态，没有驱动、运动坐标变换、陀螺仪数据或SLAM运行。陀螺仪最初报告为HWT101CT，随后用户说明100 Hz单轴输出并提供HWT101的README和产品链接，当前按HWT101记录，115200配置来自随附README。配置语法已检查，尚未实机读取、核对启用帧类型或接入100 Hz发布节点。现有小方块仅表示CAD外壳中心参考，电气接口、轴向和零位待确认。SLAM推进计划见README，真值限定用于独立评估。

## 常用入口显示整车（2026-11-03）

用户反馈未看到车，检查发现原来的雷达启动入口默认仍生成无车场景。已将 `启动雷达仿真.cmd`、`start_lidar.ps1` 与直接Linux启动脚本的默认模式统一为整车；旧的无车固定雷达测试通过 `-FixedLidar`（Linux为 `GC_CAR_MODEL=0`）保留。PowerShell与Bash语法检查通过。

已实际运行默认Windows入口，场景包含 `test_lidar` 和 `logistics_car`，通过当前GUI截图服务获取并检查了 `evidence/car-visible-now/scene.png`。Windows的 `Gazebo Sim (Gongchuang-Sim)` 窗口已恢复并置前，操作返回成功。本次是供用户查看的交互会话，结束回复时保持打开；用户关闭Gazebo窗口后会清理该会话桥接与时序节点。实际命令见 `COMMANDS-CAR-VISIBILITY.md`。

## 用户整车模型（2026-11-03）

用户提供SolidWorks整车后，已只读复制、审计并转出完整静态装配，原文件哈希全部一致。原生装配1,650,868个三角面，接地并简化后车体网格490,252面。用户确认倒装雷达和车头方向；扫描光心、零角及倒装串口角度极性仍未实测。当前暂取模型窗口带中点，约17.6 mm离地，不修改实机外参。详细来源、假设与使用方法见 `cad/README.md`。

6项C1协议、方向和几何检查通过。整车GUI检查运行30.46秒，246帧、500点/帧，仿真时间频率约10.0008 Hz，正前方圆柱0.8761305 m，原项目解析与聚类通过。自体遮挡几何检查：预测265条射线，253条与Gazebo相差不超过15 mm，一致率95.47%；并非实机识别率。当前聚类可把车身形成近距障碍组，自体过滤和完整地图算法尚未调整或验收。

证据在 `evidence/car-model/`，实际场景图为 `lidar/scene.png`。检查时方向确认尚未回复，随后用户确认；后续仅更正确认元数据，几何未改变。测试进程均已结束，时序节点日志为空。PowerShell、Bash语法通过，SDF为Valid；已知Gazebo扩展frame标签提示保留。实际命令见 `COMMANDS-CAR-MODEL.md`。

## C1参数同步

根据项目 `config/system.json`、`docs/RPLIDAR_C1_REFERENCE.md` 和[思岚C1官方规格](https://www.slamtec.com/cn/c1/spec)，将临时721点雷达改为C1 Standard配置：5000点/秒、10 Hz、每圈500点、0.72°、0.05～12 m。SDF声明15 mm测距分辨力，但GPU仍输出理想几何距离；不把该声明当作精度或噪声模型。ROS输出补充0.1 s扫描周期、0.0002 s标称点间时间，首尾不重复射线。

运行确认结果：

| 检查 | 实测结果 |
| --- | --- |
| 方向、UART分包、无效点过滤、左侧障碍聚类 | 4项unittest通过 |
| SDF检查 | Valid；保留已知Gazebo扩展frame标签提示 |
| 软件渲染首轮 | 30.55秒，225帧，500点/帧，约10.0009 Hz仿真时间频率 |
| 软件渲染确认轮 | 30.61秒，242帧，500点/帧，10.0 Hz仿真时间频率 |
| ROS时序 | scan_time约0.1 s；time_increment约0.0002 s |
| 正前方圆柱表面 | 预期0.875 m，测得0.8761305 m，误差约1.13 mm |
| 原项目Standard解析器 | 一圈500个节点，首圈标志1个，丢弃字节0 |
| 原项目聚类 | 前方圆柱聚类5点；中心约(0.8801, 0) m，宽约45.5 mm |
| GUI | 确认轮保存实际场景图，未检测到之前的显卡故障 |

第一轮结束时发现时序节点重复释放ROS上下文的退出异常，已捕获正常中断并按上下文状态清理；确认轮再次验证该修正。日常启动入口另做18秒有界检查，中断后检查无Gazebo、桥接或时序节点残留。该有界启动经WSL返回退出码1，不作为算法检查通过依据；上表两轮独立检查入口均返回0。

最终证据位于 `evidence/c1-sync-confirmed/`，包括 `lidar/result.json`、`scan.json`、`scene.png` 和各进程日志。初轮证据在 `evidence/c1-sync/`。命令清单见 `COMMANDS-C1-SYNC.md`。

这证明固定场景的扫描、角度转换、原项目解析与基础聚类链路可运行。用户将后续提供模型，因此安装位置保持50 mm测试高度，实际外参、车体遮挡和整车运动尚待同步。±30 mm厂家精度、黑色低反射率目标的6 m规格仅作为限制记录；当前无实测噪声、强度或丢点分布。整帧瞬时采样，标称点间时间不等于已模拟扫描运动畸变。地图匹配、三次扫描投票、识别率和RDK性能仍未验收。

## 图形问题修正（同日后续）

用户复启时出现 `D3D12: Removing Device`、`QGLXContext: Failed to create dummy context` 与 `Failed to create OpenGL context`。上一轮短时显卡检查不能证明稳定性；当前日常启动入口默认使用llvmpipe软件渲染，显卡模式仅保留为显式排障选项。

第一轮软件渲染检查：Gazebo窗口与扫描连续运行30秒，收到222帧、721点/帧，仿真时间频率约10.0009 Hz，正前方测距0.8753502 m；未检出上述图形故障。证据在 `evidence/graphics-fix/`。后续确认检查及实际场景图位于 `evidence/graphics-fix-confirmed/`。

第二轮确认：独立重启后观察45.38秒，收到368帧、721点/帧，仿真时间频率约10.0005 Hz，正前方测距0.8753502 m。通过Gazebo自身截图服务保存并人工检查了实际场景图 `evidence/graphics-fix-confirmed/lidar/scene.png`，场地、工位、转盘和障碍正常显示。检测脚本增加图形错误日志检查，避免仅凭服务端扫描或窗口进程存活判定成功。测试进程清理后未见Gazebo或桥接残留。图形问题修复命令在 `COMMANDS-GRAPHICS-FIX.md`。

## 已完成

- 上游main浅克隆完成，HEAD为 `4f842ef396c8c3564acff2f9b0b8b6f0018c1558`；检查时Git工作区干净。
- 官方Ubuntu 24.04.5 WSL镜像SHA256校验通过，独立发行版 `Gongchuang-Sim` 安装完成。
- ROS 2 Jazzy、Gazebo Harmonic 8.15.0与开发依赖安装完成。
- 场地包 `gongchuang_gazebo_world` 构建通过；32项unittest通过；2项CTest通过，0错误、0失败。
- 初次短时图形检查使用D3D12 / NVIDIA GeForce RTX 5070 Laptop GPU，OpenGL 4.6；用户复启失败，已按上面的修正切换默认模式。
- 增加固定模拟雷达的场景通过SDF检查。`gz_frame_id`作为Gazebo扩展标签产生SDF提示，但运行后输出frame_id确为 `lidar_link`。
- 实际启动Gazebo服务端、Gazebo窗口和单向ROS桥接，收到53帧LaserScan，每帧721点，仿真时间频率约10.0038 Hz。
- 默认测试雷达在 `(0.3, 1.2, 0.05)`、朝向+X，中央圆柱中心在 `(1.2, 1.2)`、半径25 mm。正前方扫描预期0.875 m，测得0.8753495 m，差约0.35 mm。
- 日常启动使用的 `start_lidar.sh` 也进行了12秒有界启动检查，随后发送中断结束。最终进程检查未见Gazebo、parameter_bridge或本次检查脚本残留。

## 证据

- `evidence/lidar/result.json`：扫描链路检查摘要。
- `evidence/lidar/scan.json`：实际采集的一帧扫描，未命中值写为JSON null。
- `evidence/lidar/gazebo.log`、`gui.log`、`bridge.log`：运行日志。
- `evidence/graphics.txt`、`packages.txt`、`lidar_sdf_check.txt`：环境与场景检查。
- `evidence/colcon-tests.log`、`build.log`：构建与CTest输出。
- `evidence/processes-after-check.txt`：结束后的sim用户进程清单。
- `COMMANDS.md`：实际执行的命令，含安装、网络诊断与失败尝试。

## 尚未验证

早期检查仅验证场地、图形、模拟扫描和ROS传输；最新C1同步已增加Standard解析与聚类固定场景检查。地图匹配、三次扫描投票或定位算法尚未验证，未统计算法识别率、漏检率与误检率。

历史721点测试配置已由上方最新C1配置取代。50 mm安装高度仍为测试值；回波与安装外参尚未标定，也没有车体遮挡模型。10 Hz是仿真时间频率，不是实测墙钟吞吐率或RDK性能。

本次未连接、部署或启停RDK实机设备。原有Ubuntu-22.04 / ROS Humble未升级。新增源码、文档与WSL磁盘位于 `car26_new/simulation`，另在 `car26_new/docs` 登记架构与启动入口。
