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

## 2026-11-26 圆盘精定位恢复外缘拟合（本地，未部署）

按用户要求，无雷达和独立object/disc-test重新使用原转盘外缘拟合，保留0x61确认、搜索至检出和一次9字节回复。有雷达配置、扫码/开机/录像策略、模型、相机尺寸、粗定位卡尔曼及0x62保持。未执行git回退、SSH、部署或设备启停。原C++和拟合参数未改；板端交付需校验libcar26_disc.so并重新构建ROS2。详情见docs/DISC_CIRCLE_RESTORE.md（父项目文档）及artifacts/disc_circle_restore_20261126。

# 执行权限与步骤

遵守../../../docs/database.md。允许本分项目配置、入口与文档的本地修改和无设备测试，共享源码修改在父项目任务中完成。板端写入、链路启停及实机运行须有对应授权；本轮部署授权已记录于父项目database.md，不代表今后可自行运行设备。无雷达直接QR→物块，不需要地图或confirmed字段，不创建上位机规划器。
