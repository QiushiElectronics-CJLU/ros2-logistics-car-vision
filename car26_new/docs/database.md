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

## 2026-11-26 仅有雷达版圆盘拟合已部署及过期历史清理

用户最终明确只给有雷达版恢复圆盘拟合，不部署完整雷达新功能。板端仅替换两个共享圆盘接口源码，给现有有雷达配置增加method=outer_edge及新增两项回归。无雷达/独立物块配置、圆盘测试入口、模型、原生库、相机参数和开机服务参数保持原状。ROS2构建通过，35份安装文件与源码一致，66份受保护文件哈希不变。板端226项检查无跳过，新增两项通过，原有11个分辨率断言失败与部署前相同，无新失败。原without-radar debug light_unable服务已恢复，enabled保持、NRestarts=0、帧持续更新。有雷达原RADAR_DEVICE_REQUIRED配置缺项保持，未启动有雷达设备或验收MCU闭环。

按实际mtime超过24小时清理本项目测试产物、日志、docs/history及专属归档，保留源码tests、扫码依赖、在用日志/运行锁和本次备份。删除8485个文件，共5478611507字节。备份：/root/Monthwu_archive/RDK_CJLU_V27_radar_disc_20261126_27c23ca5/project_before.tar.gz；SHA256：a997667bf612de3d233ab4eede8426db04c45da2092f4888946c934da4809fb4。清单、命令和验证见本地artifacts/radar_disc_deploy_20261126。此前关于无雷达的“本地恢复”记录不代表已部署到板端。

## 2026-11-26 圆盘精定位恢复外缘拟合（本地，未部署）

按用户要求，无雷达和独立object/disc-test重新使用原转盘外缘拟合，保留0x61确认、搜索至检出和一次9字节回复。有雷达配置、扫码/开机/录像策略、模型、相机尺寸、粗定位卡尔曼及0x62保持。未执行git回退、SSH、部署或设备启停。原C++和拟合参数未改；板端交付需校验libcar26_disc.so并重新构建ROS2。详情见docs/DISC_CIRCLE_RESTORE.md（父项目文档）及artifacts/disc_circle_restore_20261126。

## 2026-11-26 开机先扫码及work禁止录像（当前规则）

开机服务沿用`car26-object.service`，启动命令改为`start.sh without-radar debug light_unable`。不指定任务的`start.sh`也默认从二维码开始，扫码报文发送及flush成功后关闭二维码相机、打开物块相机，继续既有比赛交互。work模式下所有相机均禁止录像，即使recording.enabled=true；debug录像仍由原配置开关控制。本条覆盖此前默认object及跳过二维码的启动说明。详见[开机流程与录像策略](BOOT_FLOW.md)。

## 2026-11-25 物块倒三角圆盘定位已部署

用户明确要求部署板端，完整备份后限定同步物块几何圆心、正式相机流程、配置、独立测试入口及回归。三物块直接求中心，两物块默认3帧稳定（可配2～5），单物块无输出；0x61触发与一次9字节回复保持。板端222项回归无跳过通过，ROS2构建通过，35个安装文件与源码一致，20个受保护的模型/原生库/配置和启动文件哈希保持。恢复原debug light_unable服务及enabled设置，相机帧、UART发送持续更新，NRestarts=0；未主动发送定位请求或验收MCU闭环。备份：/root/Monthwu_archive/RDK_CJLU_V25_material_disc_20261125/project_before.tar.gz；SHA256：546e3dd9fd00e584a5ac0110a515cc08917bf0cb8de7069f31e207db9153c2b6。实际命令、差异及验证记录见artifacts/material_disc_deploy_20261125；算法见MATERIAL_DISC_CENTER.md。

2026-11-25用户授权修改物块倒三角圆盘定位，确认两物块稳定窗口为2～5帧，并随后明确要求部署板端。本轮授权备份、限定同步、回归和ROS2构建，以及恢复原本正在运行的debug light_unable服务。不开启额外设备测试、不修改MCU，0x62三标靶逻辑保持。详见[MATERIAL_DISC_CENTER.md](MATERIAL_DISC_CENTER.md)。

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

# 执行权限、步骤与已确认规则

2026-11-25 本次用户明确授权部署桌面模型：已将物块模型与类别绑定切换至 bedffa66d94d8434cade9a42dd3937f135d416857633d632a63a2af71838457f（10490514 字节）。输出索引为 redblock、yellowblock、greenblock、blackblock、lightblueblock、darkblueblock、targetOne、targetTwo、targetThree。完整备份后限定替换，板端模型加载、201 项回归、ROS2 构建及入口检查通过后恢复原 debug light_unable 服务，自启设置保留。图像精度及 MCU 闭环另行验收。备份目录：/root/Monthwu_archive/RDK_CJLU_V19_model_20261125_f5a7243d；完整执行证据见本地 artifacts/deploy_model_20261125。此前未部署说明为历史状态。

2026-11-24旧模型类别顺序纠正：此前恢复旧权重时错误沿用11月14日新模型顺序。已找到artifacts/RDK_CJLU_V01/dnn内SHA256同为0af8e289007e0ba883fdd1a6bae6f6a7ec2f0821f850443d6180cc43167dd112的原模型及配套classes.names，顺序确认为targetOne、targetTwo、targetThree、red1、black1、green1、yellow1、blue1、blue2；V05/V06归档object.names亦一致。本次按配套文件重建索引映射，更新清单并新增按模型哈希检查顺序的回归测试。旧模型权重、曝光50、增益48及debug light_unable自启保持；此前“类别顺序沿用”的结论作废。证据和部署结果见artifacts/old_model_order_20261124。

2026-11-24用户重新明确要求“换成老模型”。本轮恢复11月14日换模前备份的物块模型，SHA256为0af8e289007e0ba883fdd1a6bae6f6a7ec2f0821f850443d6180cc43167dd112，大小3412759字节，与资产清单previous_manifest_sha256一致。同步更新模型类别哈希绑定及资产清单，输出类别顺序按当次换模明确保留的原classes.names顺序，蓝色语义和串口码不变。保持曝光50、增益48及debug light_unable自启；原子替换前完整备份，模型加载/离线推理、板端回归与启动检查后恢复既有服务。效果和MCU闭环另行验收，记录见artifacts/old_model_20261124。下文此前保持新模型的说明为历史记录。

2026-11-24用户取消模型切换，要求降低曝光改善圆盘可见性。本轮保持原模型及debug light_unable自启，将light_unable的exposure_time_absolute从150降为50（15ms→5ms），gain仍48、brightness仍128。实时画面观察圆盘轮廓及表面细节改善；配置持久化后重启既有服务并核对参数，不代表圆心精度或颜色准确率验收。备份、对比画面和实际命令见artifacts/exposure_lower_20261124。

2026-11-24用户要求开机自启动改为不补光、debug模式。本轮将car26-object.service持久启动参数设为debug light_unable，删除此前仅本次开机有效的90-debug.conf覆盖，保持enabled并重启既有物块服务。无补光参数为手动曝光150、gain48、brightness128；此选项选择相机参数，不控制补光灯供电。未重启板卡，冷启动验收仍待进行。备份、实际命令和运行核验见artifacts/autostart_debug_unlit_20261124。此条覆盖下文此前开机work及默认补光的历史记录。

2026-11-24部署完成：用户明确要求“部署板端”，本轮将指令分辨率切换、补光参数选择和仅debug启用HMI等41个差异文件同步至/root/Monthwu/GongChuang_vision_26。200项板端测试无跳过全部通过，ROS2重新构建、32个安装源码文件一致性以及两种补光参数共五组入口检查通过；本地13项网页协议测试通过。核对时原car26-object.service实际active，本轮停服部署后恢复work运行，enabled设置保留；只读核验相机/UART/BPU由该进程持有，NRestarts=0，8080无监听。未主动发送定位指令、运行debug实机或修改MCU；640×360与720p切换耗时、精度、FPS及MCU闭环仍待实机验收。以下“尚未部署/本地”段落保留为过程记录，本条为当前部署状态。完整备份：/root/Monthwu_archive/RDK_CJLU_V17_deploy_20261124_37aa46f8/project_before.tar.gz；SHA256：3436a48af158b599528d903f5d37e8654f6829e56a6862fe96181c74b170dab2。证据及实际命令见artifacts/deploy_board_20261124/REPORT.md与COMMANDS.md。

2026-11-24用户要求只有debug运行Web HMI，全部业务按钮与下位机共用串口交互；随后明确选择“共用串口协议与处理入口，网页操作立即执行”。本轮授权本地服务门控、预览门控、协议/主线程共享控制、测试和文档；不要求实际UART往返。限定car26_new，不连接/部署板端或启动设备，不修改MCU。命令与运行状态见HMI.md。

2026-11-24用户要求接入有/无补光两套相机参数，并允许用现有.sh额外参数选择。本轮限定car26_new本地共享启动解析、配置、CLI与无设备测试/文档；appli仅只读取补光前150/48/128依据。不连接板端、部署或启停设备；接口仅选择相机参数，不自动开关补光灯。详见LIGHTING_PROFILES.md。

2026-11-24用户确认改为640×360实际采集，0x61请求圆盘720p、0x62进入帧请求标靶720p并用最近YOLO快照。用户随后明确板卡暂未联网、先完成本地修改。本轮仅本地源码、配置、协议、模拟回归及部署清单；不再连接板端，不部署或启停设备。源码副本和大文件只读引用备份见artifacts/RDK_CJLU_V16_modes_20261124_before/snapshot_manifest.json。

2026-11-24用户要求优化模型调用，优先FPS稳定及提升、其次精度。本轮限定原模型单任务重叠调度、单帧预取与关闭清理，完整V15备份、同输入数值验证、构建及正常/压力/恢复有界实测；不改模型权重、输入尺寸、BPU频率或协议。测试后原服务继续inactive，自启设置保留，相机/UART释放，不扩大为持续运行或其它项目操作。

2026-11-24用户要求优化采集解码，优先保证FPS稳定与上升、其次精度。本轮执行有限设备采集、同图解码和驱动缓冲对比，限定修改相机缓冲配置/读回/校验与测试、完整V14备份及构建；正常/压力/恢复实机验证后关闭测试进程，原服务inactive、自启设置保留。像素处理和模型沿用，未扩大为其它项目、持续运行或强制定位验收。

2026-11-24用户要求优化分类解码：本轮执行限定源码和配置修改、完整V13备份、原生库及ROS2构建、一致性测试和当前画面有界验证。保持NMS与既有业务协议，测试后停止本次应用并释放设备，原服务inactive、自启设置保留。不扩大为持续运行或其它项目修改。

2026-11-24用户随后明确要求“测试”，补充授权本轮有界720p物块实机运行、UART既有发送和性能采样；用户选择先测当前画面与FPS。75秒主测试和40秒辅助补测完成后均停止本次进程并释放设备，原服务保持停止。不扩大为持续运行、强制精定位或其它设备操作许可。

2026-11-24本轮授权：用户明确要求摄像头改为1280×720，采用640全图识别＋720p局部精定位，并停止当前服务。范围为本地与板端对应配置、必要模拟测试和交接文档、备份及构建检查；保持car26-object.service停止，不自动运行相机、UART、雷达或性能测试，不改变enabled自启设置。此前持续1080p约定由本轮720p要求替代。

2026-11-22本次已部署：Web三分区及0x61确认后持续检测圆盘直到有效检出、回复一次9字节偏差的流程已同步至板端/root/Monthwu/GongChuang_vision_26。板端164项测试全部通过、无跳过，ROS2构建及两入口--check-files通过。部署前物块服务已停止，本次保持inactive，不启动相机、UART或雷达，实机及MCU接收待联调。下文此前“本地未部署”等说明为过程记录；本次备份及命令见deployment.md和artifacts/deploy_hmi_disc_20261122。

2026-11-22用户更正“不是测一次，是一直测直到测到”：授权在已有0x61确认门控及9字节回复基础上，将未检出/无效偏差改为继续逐帧搜索，成功回复一次后停止；本地实现与模拟验证，不扩大为板端部署或设备启停。此条替代下文只测一帧的过程记录。

2026-11-22用户要求0x61物料任务收到MCU对应进入确认后才进行一次圆盘计算，并明确选择带两个原始逗号的9字节二进制回复，dx/dy采用int16小端。本次授权本地实现、备份及模拟验证；未部署板端或启停设备。新确认只触发当前物料阶段的一次测量，不控制Mission或强制进入0x61/0x62。详情DISC_ONCE.md，覆盖此前连续圆盘对准规则。

2026-11-22用户要求完成Web三分区、二维码结果重置及二维码/物块任务切换。本轮完成本地源码、回归检查和浏览器模拟验证，未扩大为板端部署或服务启停。按钮由正式应用主线程执行，HTTP线程不直接操作设备；语义见HMI.md。

2026-11-22部署完成：新类别、分辨率框架及新串口协议已同步至板端/root/Monthwu/GongChuang_vision_26，并恢复部署前正在运行的car26-object.service。板端132项测试全通过、ROS2构建及--check-files通过，新版UART已观察到0x71物块包。MCU接收和物理效果待联调；下文旧“仅本地/尚未部署”描述为此前过程记录。

2026-11-22最终同步：二维码状态0x60/业务0x70，物块状态0x61/业务0x71，标靶状态0x62/业务0x72。类别以assets/models/classes.name的用户给定顺序为准，lightblueblock为浅蓝、darkblueblock为深蓝；合法二维码不含]，接收端在0x70类型后读至首个0x5D结束，正文中的[不是新帧头。本轮仅本地，尚未部署。

2026-11-22用户指定当前类型码：标靶0x72、物块合并包0x71、二维码0x70；状态通知0x60/0x61/0x62。仅本地修改，尚未部署；后续历史实测段落中的旧类型码仍代表当时版本。

本文件是项目协作操作文档，不是SQL数据库结构说明。范围：本地D:/AIworkplace/RDKx5/GongChuan_vision2026/car26_new及板端/root/Monthwu/GongChuang_vision_26。遵守本项目及上级AGENTS.md，appli和其它子项目只读参考。

## 本轮授权

2026-11-22用户反馈物块类别错位并要求重新编写对应，确认blue1浅蓝、blue2深蓝。本轮按同一bin的原配部署索引重建输出索引到业务名的映射，加入模型SHA256绑定、回归测试、文档和限定部署，切换后恢复既有物块服务。模型二进制及串口语义码不变，0x61圆心达标停算流程保持。

2026-11-22后续用户要求0x61阶段YOLO与白色大圆盘圆心同时计算，圆心与画面中心两轴绝对偏差均不超过5像素后停止圆心计算、保留YOLO。本轮授权对应正式相机流程的实现、备份、部署、构建和服务切换验证；按原图像素判断，锁定持续至本次0x61阶段退出。停止此前独立圆盘预览，恢复已有car26-object.service运行正式物块链路；不新增服务或修改开机自启设置，不发明圆盘串口类型。备份及实际执行记录见artifacts/disc_yolo_20261122。

2026-11-22用户要求停止二维码，通过物块相机完成圆盘圆心算法，并确认目标是白色大圆盘。授权停止已核对的扫码预览、物块相机采图、实现外缘圆心检测及对应板端构建和测试。二维码已停止，新增独立圆盘预览输出图像圆心与偏差，不创建UART或雷达；物块自启服务保持停止、启用设置保留。运行日志和最终检查结果见artifacts/disc_center_20261122。

2026-11-22用户明确要求“部署更新板端”。本轮核对主机后完整备份、限定同步37个差异文件、替换旧类别文件、运行板端测试和构建，并在切换后恢复先前已明确授权且原本运行的物块自启服务。未新建服务、改MCU、改系统时间或启动其它设备链路。

2026-11-22后续用户要求检测到的物块全部发送，确认采用相对画面中心的有符号dx/dy；进一步要求合为一个包，num代表发送了几种物块，每种只有一个，只发送类别和框中心偏差，不发送整个框。当前本地采用0x71合并包、单字节num 0～6，每种一条类别码和int16小端dx/dy；去除全场最近物块截断，保留显式ROI及检测过滤。未部署板端、修改MCU或启停设备。

2026-11-22用户引用更新后的根command.md，要求本地落实TODO；补充确认BOOL线上为原始00/01，二维码也统一方括号帧。实现状态交流及全部帧头尾替换、相机事件与主线程发送、模拟验证和文档。状态通知不能强制控制任务。此次未部署板端、修改MCU或启停现有服务，旧服务验收不等于新协议验收。

2026-11-22用户要求项目改名为GongChuan_vision2026，授权本地工作区迁移改名及管理索引、当前文档和本地引用同步。迁移未修改appli内部内容、历史归档或其它业务项目；未扩大为板端迁移及服务启停。旧位置因Windows占用暂留空目录，无文件。

2026-11-22用户要求将物块相机功能区分为识别物块、识别标靶，并保留独立分辨率切换框架，即使最终采用统一分辨率。本轮在本地实现配置及同线程切换、模拟验证和文档；默认保留两模式1080p持续采集。此次未操作板端或启停设备，不能将旧版本服务验证作为本轮实机验收。

2026-11-21后续用户明确要求“相机始终保持1080p”，已实现物块相机单流固定采集、算法内部缩小图/原图切换，包含必要的备份、限定部署、构建和现有服务停启。当前服务恢复持续运行。启动时仍执行曝光初始化与稳定帧，后续算法切换不重复；不扩大为修改MCU或其它项目许可。

2026-11-21用户要求修正标靶检测，并明确“这条规则直接删除”，指所有目标的中心高度限制。此次完成YOLO等比例补边及原图坐标还原，删除物块/标靶中心高度过滤与配置校验字段；按用户当前实机修复指令备份、部署、构建并停启现有car26-object.service使更新生效。其它过滤规则、串口协议与模型未更改。实机保持物块识别/自动精定位运行，MCU接收与物理闭环仍未验收。

2026-11-21用户明确要求“为物块检测配置开机自启动”，授权安装、启用并启动本项目`car26-object.service`，以及交接设备所有权所需的原手动物块进程停止。已备份项目，服务直接运行`start_coloritems.sh work`，异常退出后5秒重试；该指令覆盖下文2026-11-18“无自启”的历史状态。此次systemd安装位于`/etc/systemd/system`，是本指令所需的系统集成，不扩大为其它项目服务或其它设备操作许可。未执行板卡重启或断电测试。当前物块检测及HMI由服务持续运行，串口`/dev/ttyS2`。

2026-11-18后续用户明确要求开启物块相机供浏览、切换至二维码识别并增加重置键，授权对应的独立预览启停，以及让按钮在当前页面生效所需的限定源码更新、备份、构建和扫码预览重启。当前扫码预览保持运行，未开启UART、物块识别或正式任务链路；这不扩大为其它设备或未来任意运行许可。后续重置指扫码预览结果，不代表MCU或Mission复位。

2026-11-18用户明确要求“所有修改部署板端，然后执行数据库整理”，授权本轮备份、源码/配置/入口/文档同步及构建，不需要重复确认同一部署动作。这不自动授权启动完整识别链路、安装服务或开机自启。当前已部署，ARM原生库和ROS2构建、板端90项人工/模拟测试通过，应用保持停止。

仓库未发现实际数据库文件或连接配置；本轮按项目文档整理处理，统一架构、权限、交付和验证状态，并保留旧文档快照。如用户补充实际数据库对象，另行核对范围，不推断有数据库服务。

此前用户明确授权的独立物块及QR相机测试只适用于对应测试，不能泛化为未来任意设备运行。独立扫码成功不等于UART接收或完整任务验收。

## 操作阶段

1. 理解定位：先读architecture.md和本文件，交付读deployment.md。可本地及板端只读分析；板端操作前核对SSH、hostname=RDKx5-Monthwu-01和aarch64。当前root@192.168.137.14，IP变化重新发现，不当作永久值。
2. 本地执行：允许本项目源码/配置/文档修改、编译及人工/mock测试。重大改动前完整备份，保留用户修改；不得跨项目写入。
3. 板端修改：需要对应明确授权，本轮已获授权。先清点差异及SHA256、完整备份，再限定目录原子替换并校验。不得写/tmp，不传本地build/install、缓存或Windows库，不覆盖其它项目。
4. 构建交付：执行ARM原生库、Python和ROS2检查，登记新增入口。设备、模型和协议以当前核对的源码配置为准；缺失参数不能用假值通过。
5. 链路启停：相机、UART、雷达、应用或服务的启停须有对应指令。部署和编译不等于运行授权，不自动安装自启或启动服务。
6. 效果验收：默认由用户执行；用户明确要求AI测试时，仅在该目的与设备范围内做有界验证并关闭本次资源。只使用明确允许的已有图像或测试采集，区分模拟、主机发送、MCU接收和物理动作。

## 编程和命令约定

- 不使用表情或emoji。
- 功能文件首行说明用途；每个函数、构造函数、方法、回调、嵌套函数及测试辅助函数前按AGENTS格式写函数名字、作用及逐参数意义与范围；无参数明确写无。修改到的函数应用当前格式，不批量改历史归档或第三方依赖。
- work终端安静，诊断按运行策略留档；debug显示诊断，业务、参数和报文相同。帧率关键图像核心使用C++，配置、网页及低频协调可用Python。
- 收尾提供实际命令；等待和SSH命令可省略，完整记录可存artifacts并链接，不能把计划命令当作已执行。
- 设备单一所有者、缓存有界、结果保留时间戳；不使用过期定位或旧视觉值冒充当前测量。

## 当前业务规则

无雷达版直接二维码→物块，不进行上位机规划或预扫描。二维码默认roi=null或缺省整帧，只有显式合法矩形才裁剪；保留非空UTF-8原文，四次发送及flush成功后先关闭QR再打开物块。

有雷达版仅理论规划及网页展示，不新增MCU运动协议。道路、任务点、固定障碍、设备、外参和定位来源未定，保留接口，不注入仿真真值或假标定。2026-11-22用户明确取消TODO3扫码摄像头与扫码器双硬件需求，仅保留现有摄像头扫码；扫码器选型、驱动接入及双硬件协作不再属于待办。

标靶以SERIAL_PROTOCOL.md的0x72为准；旧0x54测试不证明当前MCU闭环。部署、备份与测试见VALIDATION.md，整理前权限文档在history/20261118_before_consolidation；不从历史内容恢复旧路径或扩大授权。


## 2026-11-26 Lidar survey and UART7 gyro integration (local)

The with-radar variant accepts only [4]/[24] start confirmation for lidar surveying; it does not use the legacy camera shot/ack/voting path. Native three-point circle filtering, gyro-fixed translation matching and per-scan map-ID classification are implemented. Runtime gyro input reuses UART7 HWT101. Sensor translation is explicitly ignored. The user has confirmed the 2.4m x 2.4m, 5x5 row-major field, cell-center start approximations for IDs 4/24, left-facing 180-degree heading, and raw-byte [0x59,num,id*] packets with literal comma bytes. See [survey specification](../projects/with_radar/docs/RADAR_SURVEY.md). Build-only entry: scripts/build_radar.sh. No board deployment, hardware startup or change to the current without-radar boot service was performed.
## 2026-11-28 黑绿重叠优先黑色（仅本地）

用户要求黑绿框重叠到一定程度时默认保留黑色，尤其四颜色同帧。已在无雷达配置默认启用 `camera_processing.black_green_overlap=0.5`，重叠按交集/较小框面积计算；先做面积筛选，再删除达到阈值的绿框，保留黑框。独立物块与有雷达配置不启用；二维码X的转发和检测类别表不变。28项相关离线检查通过，无跳过。本轮授权为本地实现，未连接板端、部署或停启服务，当前网页仍用板端原版本。修改前6文件快照及实际命令见 `artifacts/black_green_priority_20261128/`；后续部署和设备启停须有对应指令。

