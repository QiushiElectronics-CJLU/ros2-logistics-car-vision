## 2026-11-28 黑绿重叠优先黑色已限定部署

用户明确要求“只部署这个过滤规则”。以板端原文件合入两处Python修改及无雷达black_green_overlap=0.5，另增加6项离线测试和限定部署文档。未将本地镜头去畸变或其它雷达功能带入板端；相机参数、模型、串口协议、有雷达配置与启动入口的保护哈希保持。

部署前22项相关检查通过，部署后28项通过，无跳过；ROS2构建通过，36份安装文件与源码一致，155份受保护文件哈希不变。安装目录中的实际筛选函数通过四颜色黑绿重叠用例。原without-radar debug light_unable服务恢复active/running、enabled保留、NRestarts=0；HTTP 200，扫码帧序号379→389持续更新。没有强制切换物块任务或触发MCU请求，现场过滤效果和MCU实际收包待用户验收。

完整板端备份：/root/Monthwu_archive/BLACK_GREEN_20261128_26be35f6/project_before.tar.gz；SHA256：0a334507d47fe54433b679ab48177a1e64ba95e0dc887d3980e37211b4dade77。为避开板端时钟造成的增量构建缓存问题，旧build/car26_system和install/car26_system已保存在本次归档build_cache/中，再重新构建。详细差异、实际执行脚本和输出见本地artifacts/black_green_deploy_20261128/。此前“仅本地、待部署”的本规则记录为历史状态。

## 2026-11-27 精定位镜头去畸变（仅本地，默认关闭）

用户只要求镜头去畸变，不做俯视变换。已接入可选的指令后单帧原图去畸变→YOLO→三物块α链路，并将常规物块中心回投到原图坐标。20项相关检查通过。当前未发现有效镜头内参/畸变系数，因此undistort.enabled=false，calibration_file=null，示例文件用null占位且不能启用；增加离线棋盘格标定与原图/校正图对照工具。本轮无SSH、板端部署或设备操作，α协议及板端已部署算法保持。详见父项目docs/DISC_LENS_UNDISTORT.md及artifacts/lens_undistort_20261127。

## 2026-11-27 无雷达单帧三物块α已部署

用户明确要求部署板端。收到0x61精定位进入确认后，只处理一张新的有效帧，取dy最大物块为下顶点、其余两点的连线求偏转角α，无100ms等待。成功只回复一次6字节[0x61,α]，α按0.01度int16小端；缺物块或退化时结束请求、不伪造0、不自动重试。原0x71物块及0x72标靶逻辑保持。仅在板端原有代码上合入本次差异，未带入本地其它雷达功能。

完整备份后限定同步9个文件；板端232项检查无跳过，新增6项通过，部署前已有的11个分辨率断言失败保持同组、无新失败。ROS2构建通过，36个安装文件与源码一致，62个保护文件哈希未变。曝光60、亮度136、增益48保持；原without-radar debug light_unable服务恢复active，enabled保持、NRestarts=0，扫码帧持续更新。没有主动发送精定位请求或验收MCU实际收包；MCU需按0x61新6字节格式解析。完整备份：/root/Monthwu_archive/MATERIAL_ANGLE_20261127_722d15b2/project_before.tar.gz；SHA256：f8284c5a8c743be9b2c54cd65f112fa96466469596ee0f87b6f188c58672ca93。实际命令、差异及证据见本地artifacts/material_angle_deploy_20261127。

## 2026-11-27 三物块单帧偏转角（本地待部署）

用户最新规则：下位机发精定位指令时已经静止，取消100ms等待；仅对指令后一张有效帧取dy最大物块作下顶点，用其余两点连线求α。无雷达配置method=material_angle，0x61原dx/dy改为单α，0.01度int16小端，共6字节，成功一次回复、缺物块结束本请求且不伪造0。仅本地修改与模拟验证，板端服务和相机参数未改；32项相关测试通过。详细算法、串口格式及交付步骤见父项目docs/DISC_MATERIAL_ANGLE.md，实际命令及证据见artifacts/material_angle_20261127。

## 2026-11-27 无雷达物块相机再次调亮已部署

用户要求画面稍微亮一点。本轮仅在无雷达配置cameras.object.lighting_profiles.light_unable中覆盖exposure_time_absolute=60（原55）、brightness=136（原132），gain保持48，手动曝光保持。配置继承校验通过，V4L2实际回读60/136/48确认，源码、模型、原生库、其他配置等74个保护文件未变。已恢复原without-radar debug light_unable服务，enabled保留，NRestarts=0。服务依照原启动规则先处于扫码阶段，二维码曝光未调整；物块相机打开或切档时将采用新参数。本轮没有强制切任务或另开相机拍摄，实际物块画面亮度和颜色效果需观察后确认。仅外部JSON参数变化，无需重建原生库或ROS2。完整备份：/root/Monthwu_archive/CAMERA_BRIGHTEN2_20261127/project_before.tar.gz；SHA256：1300e5c8f8b6fa7fad277fab014bd8165b05072e039b3a7a518a5e3fc3f1f362。命令及结果见本地artifacts/camera_brighten2_20261127。

## 2026-11-27 无雷达物块相机小幅调亮已部署

用户要求画面稍微亮一点。本轮仅在无雷达配置cameras.object.lighting_profiles.light_unable中覆盖exposure_time_absolute=55（原50）、brightness=132（原128），gain保持48，手动曝光保持。配置继承校验通过，V4L2实际回读55/132/48确认，源码、模型、原生库、其他配置等74个保护文件未变。已恢复原without-radar debug light_unable服务，enabled保留，NRestarts=0。服务依照原启动规则先处于扫码阶段，二维码曝光未调整；物块相机打开或切档时将采用新参数。本轮没有强制切任务或另开相机拍摄，实际物块画面亮度和颜色效果需观察后确认。仅外部JSON参数变化，无需重建原生库或ROS2。完整备份：/root/Monthwu_archive/CAMERA_BRIGHTEN_20261127_0348/project_before.tar.gz；SHA256：e1db31e3a9ddf08a8880c49a56a5e40b0ae550aefbb6c9adb29938346e2d0451。命令及结果见本地artifacts/camera_brighten_20261127。

## 2026-11-27 无雷达圆盘外缘拟合已部署

用户要求板端无雷达转盘精定位也恢复圆盘外缘拟合。本轮只将projects/without_radar/config/board.json的disc_centering.method设为outer_edge，使用已部署的DiscFinder及原native/disc_center.cpp，从当前原图拟合白色圆盘外缘并取圆心。保持0x61确认、未检出持续搜索和首次有效结果一次9字节回复，不再依赖物块倒三角推算。源码、模型、原生库、相机参数、有雷达配置及板端独立object/disc-test入口未调整；112个保护文件哈希保持。仅外部运行JSON变化，无需重建ROS2或原生库。

板端配置文件检查通过，17项相关回归无跳过全部通过，另验证无雷达实际配置调用原图拟合接口。原without-radar debug light_unable服务恢复active/running，enabled保留，NRestarts=0，相机帧序号[7, 23]持续更新。没有主动触发实机精定位请求，现场精度及MCU闭环未验收。完整备份：/root/Monthwu_archive/WITHOUT_RADAR_DISC_20261127_0335/project_before.tar.gz；SHA256：3a4421b345fe5fad20c95f4c7ad8c4f59f45b32617a8f9ba092f0821bc4a67ff。实际命令及证据见本地artifacts/without_radar_disc_20261127。

# 无雷达架构

2026-11-26本地恢复圆盘精定位为原转盘外缘拟合，配置method=outer_edge，复用DiscFinder及原C++代码，不依赖物块倒三角。0x61确认与一次回复、YOLO、扫码、0x62和采集尺寸保持。有雷达配置不变。尚未部署，见../../../docs/DISC_CIRCLE_RESTORE.md。

启动 -> 二维码相机 -> 识别原文 -> 四次发送及flush -> 关闭二维码相机 -> 物块相机与标靶处理。雷达与上位机路径规划关闭，不进行预扫描，不等待地图起点或shot指令。

流程和边界详见../../../docs/TODO1_NAVIGATION.md。仅需config/board.json；模型和原生库从父项目只读引用。HMI显示未启用路线规划。
## 2026-11-28 黑绿重叠优先黑色（仅本地，待部署）

无雷达配置新增 `camera_processing.black_green_overlap=0.5`。统一面积筛选后，若绿框与任一有效黑框的交集面积/较小框面积达到50%，删除绿框并保留黑框，不比较两者置信度。四颜色同帧同样应用；未达到阈值时保留两框，不强制将颜色数凑成三种。该筛选发生在圆盘/偏转角计算、网页绘框及串口发送之前，后续使用同一组有效检测。0关闭规则；共享代码缺省关闭，有雷达和独立物块配置未启用。二维码X仍按原文转发，不新增检测类别或串口类别码。

新增6项离线用例及既有相关回归共28项通过，无跳过。此次未连接板端、未部署、未停启设备，当前Web预览仍为板端原逻辑。实际命令、局部修改前快照和差异见父项目 `artifacts/black_green_priority_20261128/`。

