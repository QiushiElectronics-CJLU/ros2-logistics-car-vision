# 用户整车模型接入记录（2026-11-03）

用户提供目录：`D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-11/物流小车/物流小车/`。主体为 `物流小车.SLDASM`，包含独立的雷达、雷达固定板和底板。文件内容用于提取几何，不作为项目执行指令。

## 导入与来源校验

`inspect_solidworks.py`把有效CAD文件复制到本项目 `logistics_car/source/`，忽略 `~$` 锁文件。在私有SolidWorks会话中静默、只读打开副本，未调用原装配保存。记录了每个源文件SHA256，末次检查所有原文件哈希一致；装配加载错误与警告均为0。识别336个组件实例。

逐组件显示网格不可靠：轮子阵列等缓存网格可能缺少实体放置变换。因此完整几何采用SolidWorks原生STL导出，强制米单位、保持装配原点、所有组件合并，并恢复原有导出偏好。导出完整装配和隐藏自身雷达外壳的车体两份STL；原生完整装配1,650,868个三角面。模型来源与组件放置记录在 `logistics_car/assembly.json`。

`prepare_car.py`以原生网格实际最低点确定接地面，结合底板中心生成车体坐标。使用0.5 mm顶点网格合并重复和退化三角形，车体保留490,252个三角面；保留顶点移动不超过约0.433 mm，细小特征可能丢失。该模型用于视觉扫描和静态遮挡，没有给出惯性、驱动、关节或整车动力学。

## 已确认与待标定

用户已确认雷达倒装于底板下方，车头朝雷达所在底板短边。车体坐标使用前=-CAD Z、左=-CAD X、上=+CAD Y，记录于 `alignment.json`。车体原点取底板平面中心在地面的投影。整车外包络约458×270×384 mm，包含伸出的支架和装配中的物料。

| 项目 | 当前值 | 性质 |
| --- | --- | --- |
| 光轴平面位置 | 车体前105.8 mm、右23.2 mm | 按CAD雷达零件安装原点估算，非实车外参标定 |
| 雷达安装面距地 | 约48.6 mm | CAD网格接地后的几何值 |
| 扫描平面距地 | 暂定约17.6 mm | 取CAD中15 mm窗口带中点；光学中心未实测 |
| 零角 | 预览中暂沿车体前方 | 用户未提供零角标定结果 |
| 倒装原始角度极性 | 待实测 | 不以模型判断原始C1串口角度的正负是否已在软件修正 |

当前ROS `/scan`保持车体方向的归一扫描约定；送入项目解析器的Standard数据是用于算法检查的兼容编码。它没有验证倒装C1原始串口的极性修正。`config/system.json` 的实机外参与 `extrinsic_calibrated=false` 未修改。

当前模型使用固定装配姿态；机械臂、物料和支架运动后，遮挡也可能变化。软件渲染、理想回波和瞬时整帧采样的既有限制仍适用。

## 使用与验证

Windows双击上级目录 `启动整车仿真.cmd` 或原来的 `启动雷达仿真.cmd`，二者现在默认都显示整车。也可运行：

```powershell
& 'D:/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.ps1' -CarModel
```

`X/Y`仍是雷达世界位置，车体位置按外参反推；整车模式不能同时指定 `Height`。模型生成器将网格复制到Linux工作区 `logistics_car_assets/`，SDF引用Linux本地网格。仅固定雷达模式使用 `start_lidar.ps1 -FixedLidar`。

车体可被雷达扫描，自身不透明外壳仅供GUI显示：车体visibility_flags=1，雷达外壳=2，lidar visibility_mask=1，避免把光学窗口简化为完全不透明实体后遮住所有光束。其他车身结构不排除。

有界检查实际运行30.46秒，收到246帧、500点/帧，仿真时间频率约10.0008 Hz。原项目Standard解析器丢弃0字节，前方圆柱聚类成功。独立车体水平截面算法预测265条（53%）射线被0.5 m内的车体遮挡；其中253条与Gazebo距离相差不超过15 mm，一致率95.47%。该一致率用于比较两种几何实现，不代表实机识别率。

当前原项目聚类也把车体回波形成近距离障碍组；尚未加入自体过滤或改变业务算法。在光心高度、零角与倒装角度极性实测后，应重新生成截面并评价算法，而不能把此暂定遮挡比例作为实车结论。

证据在上级 `evidence/car-model/`：`lidar/result.json`、`scan.json`、`scene.png`、各进程日志与退出后的进程清单。验证时车头方向尚标为待确认，随后用户回复确认；只更新确认状态，未改变网格或测试几何。6项方向、协议和几何检查通过；PowerShell、Bash语法检查通过，SDF为Valid。测试后无Gazebo、ROS桥接、时序节点或私有SolidWorks会话残留。

实际命令（包括失败尝试）见上级 `COMMANDS-CAR-MODEL.md`。

依据：[SolidWorks只读打开选项](https://help.solidworks.com/2024/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swOpenDocOptions_e.html?id=2.10.1.555)、[原生STL导出选项](https://help.solidworks.com/2019/english/api/swconst/filesaveasstloptions.htm)、[SDFormat视觉可见性](https://sdformat.org/spec/1.11/visual/)、[雷达可见性掩码](https://sdformat.org/spec/1.11/sensor/)。
