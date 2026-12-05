## 2026-11-28 黑绿重叠优先黑色已限定部署

用户明确要求“只部署这个过滤规则”。以板端原文件合入两处Python修改及无雷达black_green_overlap=0.5，另增加6项离线测试和限定部署文档。未将本地镜头去畸变或其它雷达功能带入板端；相机参数、模型、串口协议、有雷达配置与启动入口的保护哈希保持。

部署前22项相关检查通过，部署后28项通过，无跳过；ROS2构建通过，36份安装文件与源码一致，155份受保护文件哈希不变。安装目录中的实际筛选函数通过四颜色黑绿重叠用例。原without-radar debug light_unable服务恢复active/running、enabled保留、NRestarts=0；HTTP 200，扫码帧序号379→389持续更新。没有强制切换物块任务或触发MCU请求，现场过滤效果和MCU实际收包待用户验收。

完整板端备份：/root/Monthwu_archive/BLACK_GREEN_20261128_26be35f6/project_before.tar.gz；SHA256：0a334507d47fe54433b679ab48177a1e64ba95e0dc887d3980e37211b4dade77。为避开板端时钟造成的增量构建缓存问题，旧build/car26_system和install/car26_system已保存在本次归档build_cache/中，再重新构建。详细差异、实际执行脚本和输出见本地artifacts/black_green_deploy_20261128/。此前“仅本地、待部署”的本规则记录为历史状态。

面向用户理解当前项目，先读[当前项目架构理解指南](PROJECT_ARCHITECTURE_GUIDE.md)：启动链、四模块关系、任务/视觉模式、文件作用及生效时刻。下文保留历次变更记录，旧条目中的入口和参数需按最新源码及部署状态核对。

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

## 2026-11-26 仅有雷达版圆盘拟合已部署及过期历史清理

用户最终明确只给有雷达版恢复圆盘拟合，不部署完整雷达新功能。板端仅替换两个共享圆盘接口源码，给现有有雷达配置增加method=outer_edge及新增两项回归。无雷达/独立物块配置、圆盘测试入口、模型、原生库、相机参数和开机服务参数保持原状。ROS2构建通过，35份安装文件与源码一致，66份受保护文件哈希不变。板端226项检查无跳过，新增两项通过，原有11个分辨率断言失败与部署前相同，无新失败。原without-radar debug light_unable服务已恢复，enabled保持、NRestarts=0、帧持续更新。有雷达原RADAR_DEVICE_REQUIRED配置缺项保持，未启动有雷达设备或验收MCU闭环。

按实际mtime超过24小时清理本项目测试产物、日志、docs/history及专属归档，保留源码tests、扫码依赖、在用日志/运行锁和本次备份。删除8485个文件，共5478611507字节。备份：/root/Monthwu_archive/RDK_CJLU_V27_radar_disc_20261126_27c23ca5/project_before.tar.gz；SHA256：a997667bf612de3d233ab4eede8426db04c45da2092f4888946c934da4809fb4。清单、命令和验证见本地artifacts/radar_disc_deploy_20261126。此前关于无雷达的“本地恢复”记录不代表已部署到板端。

## 2026-11-26 圆盘精定位恢复外缘拟合（本地，未部署）

按用户要求，无雷达和独立object/disc-test重新使用原转盘外缘拟合，保留0x61确认、搜索至检出和一次9字节回复。有雷达配置、扫码/开机/录像策略、模型、相机尺寸、粗定位卡尔曼及0x62保持。未执行git回退、SSH、部署或设备启停。原C++和拟合参数未改；板端交付需校验libcar26_disc.so并重新构建ROS2。详情见docs/DISC_CIRCLE_RESTORE.md（父项目文档）及artifacts/disc_circle_restore_20261126。

## 2026-11-26 开机先扫码及work禁止录像（当前规则）

开机服务沿用`car26-object.service`，启动命令改为`start.sh without-radar debug light_unable`。不指定任务的`start.sh`也默认从二维码开始，扫码报文发送及flush成功后关闭二维码相机、打开物块相机，继续既有比赛交互。work模式下所有相机均禁止录像，即使recording.enabled=true；debug录像仍由原配置开关控制。本条覆盖此前默认object及跳过二维码的启动说明。详见[开机流程与录像策略](BOOT_FLOW.md)。

## 2026-11-25 物块倒三角圆盘定位已部署

用户明确要求部署板端，完整备份后限定同步物块几何圆心、正式相机流程、配置、独立测试入口及回归。三物块直接求中心，两物块默认3帧稳定（可配2～5），单物块无输出；0x61触发与一次9字节回复保持。板端222项回归无跳过通过，ROS2构建通过，35个安装文件与源码一致，20个受保护的模型/原生库/配置和启动文件哈希保持。恢复原debug light_unable服务及enabled设置，相机帧、UART发送持续更新，NRestarts=0；未主动发送定位请求或验收MCU闭环。备份：/root/Monthwu_archive/RDK_CJLU_V25_material_disc_20261125/project_before.tar.gz；SHA256：546e3dd9fd00e584a5ac0110a515cc08917bf0cb8de7069f31e207db9153c2b6。实际命令、差异及验证记录见artifacts/material_disc_deploy_20261125；算法见MATERIAL_DISC_CENTER.md。

2026-11-25圆盘中心改为camera/material_disc.py复用同帧YOLO物块中心：三个直接取重心，两个按倒三角0°或±60°边重建并默认3帧稳定（可配2～5），单个不输出。正式0x61与disc-test共用模拟圆心逻辑，分辨率及9字节协议保持。部署状态见本文件最新记录，算法见[MATERIAL_DISC_CENTER.md](MATERIAL_DISC_CENTER.md)。

## 2026-11-25 粗定位α卡尔曼滤波已部署

仅YOLO粗定位α增加一维卡尔曼滤波，网页与0x72 source=0使用滤波结果；dx/dy、原始检测框、精定位α及全部门控保持。用户明确要求“部署”，完整备份后同步两份源码与新增测试；板端214项回归无跳过通过，ROS2重新构建，34个安装文件与源码一致。恢复原debug light_unable服务，enabled保留，相机帧及UART发送持续更新、NRestarts=0。模型、配置、原生库14份文件哈希不变。未主动发送对齐指令；现场平滑效果与MCU闭环另行验收。备份：/root/Monthwu_archive/RDK_CJLU_V24_coarse_alpha_20261125_5a2df064/project_before.tar.gz；SHA256：5c717dc1291f5b7ea588d37ee8e81ea63ec3647e3da77b4b63a596f361d6d877。详情见[COARSE_ALPHA_KALMAN.md](COARSE_ALPHA_KALMAN.md)，证据与实际命令见artifacts/coarse_alpha_kalman_20261125。

## 优化模型接入完成及0.7阈值

2026-11-25 优化模型已正式接入：native_raw后端使用官方hbDNN及真实对齐步长，模型SHA256为17d6b91444ffda66b583147c8185ae4c603ef293fc7c54fb849da96bed1a018f。用户随后明确要求物块YOLO置信度改为0.7，九类（含三标靶）统一应用，NMS仍0.45。208项板端回归无跳过通过，371图按0.7验证正式检测器与校准修正浮点BIN类别/数量/整数框一致；另新增三配置共享库路径测试通过。原生库和ROS2构建完成，安装源码一致；当前debug light_unable服务恢复，实际物块帧持续更新。备份/root/Monthwu_archive/RDK_CJLU_V20_native_model_20261125/project_before.tar.gz，SHA256 32cc08c8591a234d83ecfbb6c100122a19012d11eac0305b9df3c2d49e972e0a。新增脚本scripts/build_bpu.sh只构建，不启动设备。现场漏检/误检及MCU闭环另行验收。

## 2026-11-25 优化模型正式接入

物块模型切换为校准补边修正并摘除六个Dequantize的17d6b914版本。models.object.backend=native_raw，native_library=libcar26_bpu.so；推理通过官方hbDNN接口读取真实stride及逐通道scale，融合候选解码，保留原有NMS、坐标取整、颜色参数、预取与单设备所有者。新增构建入口 bash scripts/build_bpu.sh（仅构建，无设备启动），随后 bash scripts/build.sh。板端完整备份后限定部署，回归与371图正式检测器对照通过再恢复既有服务；结果见 artifacts/integrate_raw_20261125。旧模型不应配合native_raw配置混用；回滚需模型、绑定、配置、推理源码一并恢复。

## 2026-11-25 debug预览地址输出

用户要求debug启动时打印Web预览地址。HmiModule在成功绑定并启动HTTP线程后，打印“Web 预览地址：http://实际IP:实际端口/”，flush立即输出。通配监听0.0.0.0时读取当前UP网卡IPv4，不硬编码板端IP；无可用外网卡地址则显示本机127.0.0.1。正式流程、二维码测试及圆盘测试共用该入口；work、HMI关闭、帮助及仅检查不输出预览就绪地址，绑定失败也不误报。实际地址同时记录在/api/status的hmi.preview_urls。service模式输出可由journalctl查看。

本轮授权限定HMI输出、相关测试、部署和恢复原debug light_unable服务。无新启动入口、模型、协议或原生库修改；ROS2构建并核对安装源码。交付证据与命令见artifacts/debug_web_url_20261125。

## 2026-11-25 启动前自动清理（当前规则）

用户要求每次启动前停止其它进程节点。统一start.sh的所有真实设备分支先通过scripts/start_guard.py预检参数和配置，停止ExecStart归属于本项目的其它服务，再按实际运行入口/配置路径清理本项目旧进程及子节点；先SIGTERM等待12秒，再SIGKILL等待3秒，残留则中止新启动。通过真实cgroup保留当前调用者所属service，不自停或形成启动死锁。保护自身及祖先进程；用pidfd和启动时间防止PID复用误伤。其它项目、系统服务、引用项目脚本的查看命令不属于清理对象。

启动交接以锁串行化，运行实例继承互斥锁。手动启动会自动停止已有项目服务，无需预先执行systemctl stop；此时自启enabled设置保留，但服务维持停止直到再次systemctl start或开机。以后从service启动也会接管手动进程。--help、--check、--check-files、离线--image不清理、不停止当前任务。work只记录log/startup/cleanup.log；debug同时显示清理动作。

本次授权包括部署自动清理、停止既有项目进程及验证手动/service交接，最终恢复原debug light_unable开机服务。详细备份、命令及检查记录见artifacts/startup_cleanup_20261125；未重启板卡，不新增模型精度或MCU验收结论。以下“手动运行前需先停止服务”为此前规则，现由自动清理替代。

## 2026-11-25 统一启动入口（当前规则）

正式启动和独立测试统一为根目录 `start.sh`，旧 `start_coloritems.sh`、`start_qr_test.sh`、`start_disc_test.sh`、`scripts/start.sh` 及两分项目的启动包装已移入部署备份。构建脚本和仿真工具保留。

用法：`./start.sh [object|without-radar|with-radar|qr-test|disc-test] [work|debug] [light_enable|light_unable] [--check|--check-files]`。任务与两组参数可任意排序，各最多指定一次。默认 `object work light_enable`；`coloritems` 是 `object` 别名，`light_able` 是 `light_enable` 旧名，内部配置继续使用 `light_able`。此次默认物块入口与既有开机业务一致；二维码到物块全流程用 `without-radar`。有雷达仍需补齐真实场地和设备参数。

`work` 安静运行且不提供 Web HMI，`debug` 输出诊断并提供 Web HMI。补光选项只选择物块相机UVC参数，不切换灯电源；二维码相机参数不受该选项影响。`qr-test` 只运行二维码，最多一小时、无UART；`disc-test` 沿用圆盘测试，可追加 `--config/--image/--output/--maximum-seconds`。测试也遵守work/debug门控。只检查参数不打开设备。

开机服务沿用 `car26-object.service`，`ExecStart=/root/Monthwu/GongChuang_vision_26/start.sh debug light_unable`，直接执行同一脚本并通过exec交接Python进程，异常5秒重试，SIGTERM释放整个服务控制组。手动运行设备前先 `systemctl stop car26-object.service`，结束后按需 `systemctl start car26-object.service`。开机参数编辑 `service/car26-object.service` 后：`install -m 644 service/car26-object.service /etc/systemd/system/car26-object.service`、`systemctl daemon-reload`、`systemctl restart car26-object.service`。本次授权包含修改板端启动入口、配置开机服务及切换现有运行服务；不进行重启或断电测试。

此前其它入口说明为历史记录；本条优先。备份、检查与实际命令见 `artifacts/unified_start_20261125`。

# 项目架构

2026-11-25 本次用户明确授权部署桌面模型：已将物块模型与类别绑定切换至 bedffa66d94d8434cade9a42dd3937f135d416857633d632a63a2af71838457f（10490514 字节）。输出索引为 redblock、yellowblock、greenblock、blackblock、lightblueblock、darkblueblock、targetOne、targetTwo、targetThree。完整备份后限定替换，板端模型加载、201 项回归、ROS2 构建及入口检查通过后恢复原 debug light_unable 服务，自启设置保留。图像精度及 MCU 闭环另行验收。备份目录：/root/Monthwu_archive/RDK_CJLU_V19_model_20261125_f5a7243d；完整执行证据见本地 artifacts/deploy_model_20261125。此前未部署说明为历史状态。

2026-11-24旧模型类别顺序纠正：此前恢复旧权重时错误沿用11月14日新模型顺序。已找到artifacts/RDK_CJLU_V01/dnn内SHA256同为0af8e289007e0ba883fdd1a6bae6f6a7ec2f0821f850443d6180cc43167dd112的原模型及配套classes.names，顺序确认为targetOne、targetTwo、targetThree、red1、black1、green1、yellow1、blue1、blue2；V05/V06归档object.names亦一致。本次按配套文件重建索引映射，更新清单并新增按模型哈希检查顺序的回归测试。旧模型权重、曝光50、增益48及debug light_unable自启保持；此前“类别顺序沿用”的结论作废。证据和部署结果见artifacts/old_model_order_20261124。

2026-11-24用户重新明确要求“换成老模型”。本轮恢复11月14日换模前备份的物块模型，SHA256为0af8e289007e0ba883fdd1a6bae6f6a7ec2f0821f850443d6180cc43167dd112，大小3412759字节，与资产清单previous_manifest_sha256一致。同步更新模型类别哈希绑定及资产清单，输出类别顺序按当次换模明确保留的原classes.names顺序，蓝色语义和串口码不变。保持曝光50、增益48及debug light_unable自启；原子替换前完整备份，模型加载/离线推理、板端回归与启动检查后恢复既有服务。效果和MCU闭环另行验收，记录见artifacts/old_model_20261124。下文此前保持新模型的说明为历史记录。

2026-11-24用户取消模型切换，要求降低曝光改善圆盘可见性。本轮保持原模型及debug light_unable自启，将light_unable的exposure_time_absolute从150降为50（15ms→5ms），gain仍48、brightness仍128。实时画面观察圆盘轮廓及表面细节改善；配置持久化后重启既有服务并核对参数，不代表圆心精度或颜色准确率验收。备份、对比画面和实际命令见artifacts/exposure_lower_20261124。

2026-11-24用户要求开机自启动改为不补光、debug模式。本轮将car26-object.service持久启动参数设为debug light_unable，删除此前仅本次开机有效的90-debug.conf覆盖，保持enabled并重启既有物块服务。无补光参数为手动曝光150、gain48、brightness128；此选项选择相机参数，不控制补光灯供电。未重启板卡，冷启动验收仍待进行。备份、实际命令和运行核验见artifacts/autostart_debug_unlit_20261124。此条覆盖下文此前开机work及默认补光的历史记录。

2026-11-24部署完成：用户明确要求“部署板端”，本轮将指令分辨率切换、补光参数选择和仅debug启用HMI等41个差异文件同步至/root/Monthwu/GongChuang_vision_26。200项板端测试无跳过全部通过，ROS2重新构建、32个安装源码文件一致性以及两种补光参数共五组入口检查通过；本地13项网页协议测试通过。核对时原car26-object.service实际active，本轮停服部署后恢复work运行，enabled设置保留；只读核验相机/UART/BPU由该进程持有，NRestarts=0，8080无监听。未主动发送定位指令、运行debug实机或修改MCU；640×360与720p切换耗时、精度、FPS及MCU闭环仍待实机验收。以下“尚未部署/本地”段落保留为过程记录，本条为当前部署状态。完整备份：/root/Monthwu_archive/RDK_CJLU_V17_deploy_20261124_37aa46f8/project_before.tar.gz；SHA256：3436a48af158b599528d903f5d37e8654f6829e56a6862fe96181c74b170dab2。证据及实际命令见artifacts/deploy_board_20261124/REPORT.md与COMMANDS.md。

2026-11-24本地HMI改为仅debug启用；work不启动HTTP或编码网页JPEG。网页重置/任务切换生成与MCU相同的[qr_reset]/[task_qr]/[task_object]命令帧，经有界队列、CommandParser及主线程统一处理，UART两种模式均可控制；网页不等待MCU回环、不伪造UART读写。具体见HMI.md及MCU_SERIAL_PROTOCOL.md。未部署、未启动设备，本条覆盖下文Web常开与独立网页控制路径的历史描述。

2026-11-24本地新增补光参数接口：现有启动脚本接受light_able/light_unable，配置继承后选择物块相机UVC参数，重开block/disc/target均沿用。默认50/16/128，旧项目无补光150/48/128；不改变二维码及指令分辨率流程。尚未部署，接口和来源见LIGHTING_PROFILES.md。

2026-11-24最新本地规则（尚未部署）：用户确认平时实际采集640×360，YOLO仍补边至640×640；收到原始5B 61 2C 01 5D后切1280×720搜索圆盘，检出后只产生一次既定9字节回复并恢复640×360。收到原始5B 62 2C 01 5D后，冻结当时最近一次有效YOLO结果，切1280×720按其框映射的局部ROI精定位，期间暂停YOLO；不再按三靶角度条件自动进入。结束/取消及原有退出条件后恢复640×360。本轮板卡未联网，用户要求先完成本地修改，未部署、构建或运行板端。此条覆盖下文此前持续720p和0x62完全被动的历史说明。 当前三采集档位为block=640×360、disc/target=1280×720，单设备所有者与双缓冲保持；详见COMMAND_CAPTURE_MODES.md。

2026-11-24模型调用优化：models.object.overlap_capture=true，唯一BPU工作线程执行原模型，唯一相机线程在等待期间预取一张下一帧；任务及预取均有界，原read时间戳随帧保留。确认/精定位/重开切换丢弃预取并保留原门控。正常网页负载29.95FPS、压力29.74、恢复29.87；BPU仍约15.7ms，预取后额外等待约0.04ms。179项板端测试及6组36张量同输入对照通过。详见INFERENCE_OVERLAP.md；服务停止且设备已释放。

2026-11-24采集优化：物块相机增加buffer_count=2，启动核对驱动读回，缺省配置仍1；默认block/target共享双缓冲并保持单一设备所有者。720p/MJPG/30FPS及像素解码、分类模型保持。正常网页负载约22FPS、5秒窗口约21.8～22.2，高频完整状态压力下约17、解除后恢复22。3缓冲无明显增速且增加排队，未采用。约20ms短测图像交付年龄代价见CAPTURE_BUFFERS.md。测试结束，服务停止且设备释放。

2026-11-24分类解码优化：新增camera/candidates.py及native/yolo_candidates.cpp，C++保守筛选原始logit后仅对候选计算概率，保留原类别、DFL、NMS和坐标规则。169项板端测试及30组同张量对照通过。配对后处理6.75→2.37ms，完整FPS仍约14.97；实时后处理采样约3.08ms。三配置共用候选ARM库，详见CANDIDATE_POSTPROCESS.md。测试结束，服务停止且设备已释放。

2026-11-24后续实机测试：用户选择当前画面与FPS，720p MJPG设备回读30FPS，应用75秒窗口14.97FPS、均值66.66ms/帧，40秒补测同为14.97FPS。三标靶精定位未触发，本轮未验收圆心精度。测试后释放相机/UART，car26-object.service继续inactive，enabled设置保留。详见artifacts/720p_live_20261124/REPORT.md。

2026-11-24当前配置：按用户要求改为持续1280×720 MJPEG采集、请求30fps，block/target两模式均为720p。YOLO对完整画面缩至640×360并等比例补边为640×640识别；三标靶满足原门控后，在同一720p原图的三个局部ROI内精定位，期间暂停YOLO。模式切换不重开相机。YOLO偏差原点仍为(320,180)，精定位及圆盘原图偏差原点为(640,360)，使用720p原生像素。此条覆盖下文此前默认1080p的描述；历史实测数值保留。当前服务已按用户要求停止，本次不自动启动。

2026-11-22本次已部署：Web三分区及0x61确认后持续检测圆盘直到有效检出、回复一次9字节偏差的流程已同步至板端/root/Monthwu/GongChuang_vision_26。板端164项测试全部通过、无跳过，ROS2构建及两入口--check-files通过。部署前物块服务已停止，本次保持inactive，不启动相机、UART或雷达，实机及MCU接收待联调。下文此前“本地未部署”等说明为过程记录；本次备份及命令见deployment.md和artifacts/deploy_hmi_disc_20261122。

2026-11-22用户最新更正（本地未部署）：收到0x61确认后持续逐帧检测圆盘，直到有效检出才回复一次9字节偏差并停止；未检出或无效偏差继续检测，不设置搜索超时。未收到确认时不检测，YOLO继续。退出物料阶段或关闭应用取消搜索；此条替代下文“只检测一张原图”的描述，当前详细规则见DISC_ONCE.md。

2026-11-22最新圆盘规则（本地未部署）：正式0x61物料阶段仅收到MCU原始5B 61 2C 01 5D确认才对之后新采集的一张原图检测一次，成功回复9字节5B 61 2C dxLE16 2C dyLE16 5D，空闲不检测、不再持续搜索至5像素达标。YOLO继续。此次为状态通知增加明确的0x61确认例外，不强制切换Mission或标靶模式；其他状态仍只记录。接口与边界见DISC_ONCE.md，此条覆盖下文历史圆盘持续计算及状态通知完全被动的说明。

2026-11-22 Web三分区本地完成：二维码/物块窗口固定同时呈现，关闭或过期画面黑屏；TX/RX各保留独立原始记录；正式应用接入二维码结果重置和二维码/物块任务切换，HTTP只排队，由主线程执行。结果在扫码交接后保留，重置不改变当前任务。雷达/规划放入折叠区。尚未部署本次修改；接口与验证见HMI.md。此条覆盖下文此前“正式Application不注册重置回调”的历史说明。

2026-11-22类别映射修正：业务类别目录classes.name与模型输出索引分离；当前bin使用yolo11_x5.classes.json明确绑定索引和SHA256，按red/yellow/green/black/lightblue/darkblue/targetOne/targetTwo/targetThree解码。用户确认blue1浅蓝、blue2深蓝。串口语义码保持，详见MODEL_CLASS_MAPPING.md；下文早期将classes.name行号当作模型索引的说明由本条覆盖。

2026-11-22后续：正式0x61物块阶段同帧执行YOLO和白色大圆盘圆心计算；原始采集图上两轴绝对偏差均<=5像素时锁定，停止该阶段后续圆盘计算，YOLO继续。重新进入0x61重置；0x62三标靶精定位独立。配置disc_centering，状态及验证口径见DISC_CENTER.md；圆盘偏差发布HMI，不新增UART类型。

2026-11-22部署完成：新类别、分辨率框架及新串口协议已同步至板端/root/Monthwu/GongChuang_vision_26，并恢复部署前正在运行的car26-object.service。板端132项测试全通过、ROS2构建及--check-files通过，新版UART已观察到0x71物块包。MCU接收和物理效果待联调；下文旧“仅本地/尚未部署”描述为此前过程记录。

2026-11-22最终同步：二维码状态0x60/业务0x70，物块状态0x61/业务0x71，标靶状态0x62/业务0x72。类别以assets/models/classes.name的用户给定顺序为准，lightblueblock为浅蓝、darkblueblock为深蓝；合法二维码不含]，接收端在0x70类型后读至首个0x5D结束，正文中的[不是新帧头。本轮仅本地，尚未部署。

2026-11-22用户指定当前类型码：标靶0x72、物块合并包0x71、二维码0x70；状态通知0x60/0x61/0x62。仅本地修改，尚未部署；后续历史实测段落中的旧类型码仍代表当时版本。

2026-11-22后续物块发送改为单包全类别：0x71类型、单字节num（发送的物块种类数0～6），每种一条类别码及框中心相对画面中心的int16小端dx/dy，不发送整个框，不再仅取最近一块。同类异常重复候选取ROI内最高置信度，num=0明确发送当前空帧。标靶报文仍独立，精定位暂停YOLO时不伪发物块空包。完整格式见SERIAL_PROTOCOL.md，本轮仅本地验证。

2026-11-22依command.md及用户确认新增状态交流：所有上位机发往MCU报文使用`[`/`]`，包含二维码0x70；Flagnum=0x61物料转盘、0x62标靶，BOOL使用原始00/01。双端各状态独立记录，收到通知不控制相机或Mission。相机将真实模式进入/退出写入有界事件队列，与帧原子取出后由主线程发UART；关闭成功后发送退出。细节及二维码不含]的分帧规则见STATE_EXCHANGE.md。本轮仅本地，板端服务仍是此前版本。

2026-11-22本地工作区改名为GongChuan_vision2026，源码仍位于内部car26_new。项目名称变更不改变四模块、ROS包名及板端现有路径。

2026-11-22本地新增物块相机双功能分辨率框架：`cameras.object.recognition_modes.block`（物块识别）与`target`（标靶圆心定位）分别配置采集width/height/fps。默认两者均1920×1080@30，继续保持单流；物块YOLO处理图仍由cameras.object.width/height指定为640×360，并保留YOLO标靶粗定位作为自动进入精定位的门控。模式采集参数相同时仅切算法；不同时在同一相机线程内清空旧结果、释放设备、按目标配置重开、初始化曝光并等待稳定帧，结束/超时/丢失后恢复block配置。状态recognition_mode显示block或target，vision_mode保留yolo/circle兼容。标靶种子及框尺度按目标模式实际尺寸映射；同流强制等比例映射，不同流使用target_focus.mode_transform校正视场。缺省recognition_modes的旧配置仍使用公共capture_*。本次仅本地完成，未部署或切换板端现有服务；以下2026-11-21设备验证属于此前版本。

2026-11-21后续按用户要求，物块相机改为持续1920×1080采集，YOLO处理其640×360缩小图，精定位处理同一流的1080p原图。进入/退出精定位均不释放相机、不改曝光、不丢稳定帧；只有应用启动时初始化设备。报文source=0仍为640×360坐标，source=1仍为1080p偏差；模式视场映射改为同帧等比例映射，不使用旧跨分辨率mode_transform。状态capture_width/capture_height显示实际采集设置，width/height显示当前算法图像。板端106项测试和构建通过，实机YOLO约10～11处理帧/秒。后续实测见VALIDATION.md。

2026-11-21标靶检测修正已部署：YOLO输入等比例缩放并居中填充114灰边，解码时撤销补边和缩放还原原图坐标；物块、标靶的中心高度过滤整体删除，不再使用max_center_y_ratio。面积及重叠过滤保留。板端105项测试和ROS2构建通过；实机已由YOLO触发1080p圆心精定位并发送0x55。记录见VALIDATION.md最新节。

2026-11-21当前运行由`car26-object.service`管理，开机直接启动`start_coloritems.sh work`（物块及标靶识别，跳过二维码），HMI端口8080，串口`/dev/ttyS2`。用户已明确授权本项开机自启；服务源文件`service/car26-object.service`，异常退出5秒重试。启用状态及当前识别、JPEG预览已核验，尚未重启板卡做冷启动验收。下文2026-11-18预览/停止状态属于历史记录；服务管理与备份见deployment.md最新节。

2026-11-18后续增加camera/preview.py的QrPreviewState及HMI可选重置回调。独立扫码预览使用它维护可清空的内容、计数、时间及重置代次，拒绝重置前开始采集的旧帧；正式Application不注册重置回调，不改变任务状态机或MCU行为。界面增加成功结果区与重置按钮，前端防止重置前GET响应回填旧值。新版本板端97项人工/模拟测试及ROS2构建通过；当前依用户指令保留独立扫码预览，完整识别应用仍未启动。

2026-11-18本轮修改已部署至/root/Monthwu/GongChuang_vision_26。当前ARM原生库和ROS2构建、板端90项人工/模拟测试通过，应用保持停止；设备效果与MCU闭环另行验收。本地源码范围car26_new，appli及其它项目只读参考。

## 四模块

| 模块 | 位置 | 职责 |
| --- | --- | --- |
| 摄像头 | car26/camera | 唯一相机线程；扫码、YOLO、圆定位、过滤、预览及可选录像 |
| 雷达 | car26/radar | 唯一C1线程；查询、扫描解析和聚类 |
| 通信 | car26/communication | 主线程独占MCU UART；命令解析、编码和部分写入补齐 |
| HMI | car26/hmi | 读取有界快照，显示图像、通信、雷达和理论路径 |

application.py协调模块和资源，mission.py为无设备状态机，types.py定义不可变结果，telemetry.py保存有界状态、100条事件及各角色最新预览。planning.py和navigation.py是可选规划辅助，不新增运动报文。

## 分项目

无雷达配置projects/without_radar/config/board.json：entry=qr、radar.enabled=false、navigation.enabled=false。启动直接二维码→物块，不做预扫描、不等待起点或shot、不创建规划器，不需要route.json。

有雷达配置projects/with_radar/config/board.json：dynamic规划，地图在同目录route.json。设备device为空，外参未标定，地图confirmed=false，定位快照未指定；不填仿真真值或假参数。当前只实现理论规划及网页显示，未进行实车定位和运动验收。细节见TODO1_NAVIGATION.md。

根start.sh默认无雷达，支持without-radar或with-radar；start_coloritems.sh直接物块。两版共用源码、资产和原生库，路径以最终配置目录解析。

## 二维码

2026-11-22用户明确取消“扫码摄像头＋扫码器”双硬件需求（原TODO3/NR-09）。二维码阶段仅保留现有摄像头扫码，不接入额外扫码器。

打开QR相机 → OpenCV解码 → 必要时pyzbar回退 → 首个非空UTF-8结果 → 四次5B 70原文5D发送 → flush → 关闭QR相机 → 打开物块相机。

roi=null或缺省将完整图像交给两个解码器；显式[x,y,width,height]才裁剪，越界拒绝。物块ROI和地图ROI不限制扫码。状态显示有效qr_roi与vision_mode=qr。原新架构本已整帧，本次将默认配置和四角测试明确化。

成功扫码保存独立单槽事件，不被后续空帧覆盖；保留原帧序号和采集时间，主循环仍拒绝过期帧。非法UTF-8只拒绝当前内容，备用解码器继续检查空码或非法码之后的候选；不裁剪原文空格，也不恢复早期数字任务码规则。

四次write和flush成功才交接；写入失败不打开下一相机。主机发送不等于MCU接收，ACK、整体发送超时和长度上限仍待完善。

## 物块与标靶

2026-11-22新增白色大圆盘外缘圆心独立测试入口`start_disc_test.sh`：物块相机采集1080p，C++进行白色分割及可见弧椭圆拟合，HMI显示圆心和相对画面中心偏差。通过尺寸、弧覆盖及支持率排除夹具小孔，失败清空结果。详细算法、参数和图像中心定义见`DISC_CENTER.md`。

QR阶段不加载YOLO；物块角色打开时加载YOLO11 BPU模型。输入按比例缩放补边并在输出时还原坐标。颜色物块按面积、重叠和显式ROI过滤，各有效类别全部合包发送，不按参考点选取唯一物块；物块与标靶均不限制中心高度。

三类标靶各一个且几何有效时，拟合统一α，范围[-90°,90°)。YOLO输出标靶二640×360处理图中心差。|α|<=3°且标靶二唯一最近时，同一线程暂停全部YOLO，改用持续1080p采集流的原图定位三个圆心，更新α及标靶二偏差；不重开相机或重设曝光。缺圆不发送旧数据；角度超限、丢失或总超时、MCU结束/取消均恢复缩小图YOLO。

当前标靶为0x72十字节帧，颜色物块为0x41～0x46。0x54、标靶绝对坐标和两两连线角度属于旧版本。协议见SERIAL_PROTOCOL.md，流程见TODO2_ALIGNMENT.md。

## 雷达与规划

C1使用460800、8N1和Standard模式。原始顺时针角转换为车体+x向前、+y向左，经实测安装外参及同步定位转换到场地坐标。只沿确认的道路图搜索，并按障碍、车体外接圆和余量避碰。

定位缺失、过期、坐标系不符或外参未确认时撤下路线。保留任务内已观测阻断，不将缺少回波等同于道路清空；容量超限锁定无路线。实机定位生产者、自体回波过滤、车辆运动约束及真实场地仍待完善。

旧full入口WAIT_START→WAIT_SHOT→COLLECT及三次扫描地图上报保留兼容，不是新分项目动态规划。Windows simulation是独立Gazebo/Cartographer参考，不向实机注入出生点或真值。场地要求见SLAM_FIELD_CONSTRAINTS.md。

## 资源和验证

角色切换先关闭并join旧线程，再开新设备。read阻塞导致5秒关闭超时时报告CAMERA_STOP_TIMEOUT，不开下一相机；Python不能强制终止阻塞线程，保留为硬件验收项。

work与debug业务和报文相同，前者诊断留档、后者显示终端，不保证相同帧率。SIGINT/SIGTERM释放所持资源。采集时间是主机read前的单调时刻，不是曝光或精确硬件同步证据。

当前检查见VALIDATION.md。旧架构和协议文档逐字保存在history/20261118_before_consolidation，历史内容不覆盖本页。


## 2026-11-26 Lidar survey and UART7 gyro integration (local)

The with-radar variant accepts only [4]/[24] start confirmation for lidar surveying; it does not use the legacy camera shot/ack/voting path. Native three-point circle filtering, gyro-fixed translation matching and per-scan map-ID classification are implemented. Runtime gyro input reuses UART7 HWT101. Sensor translation is explicitly ignored. The user has confirmed the 2.4m x 2.4m, 5x5 row-major field, cell-center start approximations for IDs 4/24, left-facing 180-degree heading, and raw-byte [0x59,num,id*] packets with literal comma bytes. See [survey specification](../projects/with_radar/docs/RADAR_SURVEY.md). Build-only entry: scripts/build_radar.sh. No board deployment, hardware startup or change to the current without-radar boot service was performed.
