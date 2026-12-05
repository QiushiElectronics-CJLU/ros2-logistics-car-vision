# 当前项目架构理解指南

核对日期：2026-11-28。面向现场改题、定位文件及理解程序关系。本文依据当前本地源码与项目部署记录整理；本轮未连接板端，不代表已经核实板端实时进程或文件。已有历史文档中的旧入口、旧分辨率和旧协议不可直接套用。

配套阅读：[现场命令与构建](FIELD_OFFLINE_GUIDE.md)、[OpenCV方法和改题速查](OPENCV_QUICK_REFERENCE.md)、[完整MCU协议](MCU_SERIAL_PROTOCOL.md)。

## 1. 项目负责什么，在哪里运行

这套程序在RDK X5上完成相机采集、扫码、物块与标靶识别、几何定位以及MCU串口交互；debug模式另外提供浏览器画面和状态。有雷达分支还包含C1、陀螺仪、测绘及理论规划相关代码，其部署状态要另行核对。

| 名称/位置 | 含义 |
| --- | --- |
| `D:\AIworkplace\RDKx5\GongChuan_vision2026` | Windows工作区，包含当前源码、旧项目及历史资料 |
| 工作区下`car26_new/` | 当前开发源码根目录，本文后续路径均相对此目录 |
| `/root/Monthwu/GongChuang_vision_26` | 板端项目根；部署时把car26_new的内容放在这里，不再额外套一层car26_new |
| `car26_system` | ROS2包名，位于`src/car26_system` |
| `car26` | Python业务包名，位于`src/car26_system/car26` |
| `car26-object.service` | systemd服务名；名字沿用旧称，当前服务源文件实际启动先扫码再物块 |
| 外层`appli/`及旧启动脚本 | 历史参考；不要与car26_new的入口混用 |

当前正式入口是**单个Python应用，内部由线程和主循环协作**。摄像头、雷达、通信、HMI是功能模块，并非四个独立ROS节点；当前`launch/car26.launch.py`用ExecuteProcess启动应用，业务本身不创建ROS节点。

## 2. 总体关系图

```mermaid
flowchart TD
    S[手动启动或systemd] --> E[start.sh与启动保护]
    E --> C[CLI加载并校验配置]
    C --> A[Application 主线程协调]
    A <--> M[Mission 任务状态机]
    A <--> V[Camera 相机与视觉计算]
    A <--> U[Communication MCU串口]
    U <--> MCU[MCU 下位机]
    A <--> R[可选雷达与陀螺仪分支]
    R --> N[可选测绘与规划]
    A --> T[Telemetry 状态与预览快照]
    V --> T
    U --> T
    R --> T
    T --> H[debug HMI网页]
    H --> Q[有界控制请求队列]
    Q --> A
```

主线程决定做什么、何时切相机和何时发报文；相机模块计算视觉结果。HMI读状态并提交控制请求，实际设备动作仍由主线程接管，HTTP线程不直接发UART。

## 3. 从开机到业务运行的调用链

```text
开机自启：/etc/systemd/system/car26-object.service
手动运行：bash start.sh [任务] [work/debug] [补光参数档]
                      |
                      v
start.sh：解析参数、选最终JSON、将src/car26_system加入PYTHONPATH
                      |
                      v
scripts/start_guard.py：真实设备启动前协调旧服务/进程和互斥锁
                      |
                      v
python3 -m car26 --config ... --mode ... --lighting ...
                      |
                      v
__main__.py -> cli.py -> config.py -> Application.run()
```

`--help`直接退出；正式流程的`--check`/`--check-files`经过配置检查后退出，不创建Application，不清理已有任务。独立测试有自己的检查分支。真实启动会接管本项目旧实例；手动接管后，原systemd服务不会在手动程序退出时自动恢复。

| 启动任务 | 最终配置/脚本 | 主要行为 |
| --- | --- | --- |
| 默认或`without-radar` | `projects/without_radar/config/board.json` | QR → OBJECT；不开雷达/规划 |
| `object`，别名`coloritems` | `config/board-object.json` | 直接物块阶段，跳过扫码 |
| `with-radar` | `projects/with_radar/config/board.json` | 启用所配雷达、测绘/规划分支；需核对设备、参数和部署范围 |
| `qr-test` | `scripts/qr_preview_entry.py`，读`config/board.json` | 独立扫码预览，不创建MCU UART |
| `disc-test` | `scripts/disc_preview.py`，读独立物块配置及圆盘参数 | 圆盘外缘拟合测试，不创建MCU UART；不等于正式三物块α请求 |

当前服务源文件的ExecStart为`start.sh without-radar debug light_unable`。work不提供HMI且禁止录像；debug提供配置允许的HMI，录像仍需配置开启。补光选项只选物块相机参数档，不控制灯电源。

## 4. 四模块与主线程各做什么

| 部件 | 关键文件 | 职责与输出 |
| --- | --- | --- |
| 应用协调 | `car26/application.py` | 创建模块，接收命令，消费新结果，检查时效，执行任务动作和资源释放 |
| 任务状态机 | `car26/mission.py` | 保存QR、QR_SENDING、OBJECT等阶段；返回send/flush/camera等动作，由应用执行 |
| 摄像头模块 | `car26/camera/module.py` | 管理QR/物块相机角色、采集线程、模式切换、视觉算法及最新CameraFrame |
| 雷达模块 | `car26/radar/module.py`、`protocol.py`、`processing.py` | C1扫描线程、数据解析和处理，提供最新RadarFrame；无雷达配置不启动扫描线程 |
| 通信模块 | `car26/communication/module.py`、`protocol.py` | MCU UART由主线程轮询和发送；协议编码与设备I/O分开 |
| HMI模块 | `car26/hmi/module.py`、`index.html` | HTTP状态API、图像预览、debug控制请求；HTTP服务有自己的线程 |
| 公共结果结构 | `car26/types.py` | Detection、CameraFrame、RadarFrame等；携带序号、时间戳、坐标及结果 |
| 状态快照 | `car26/telemetry.py` | 线程间受锁保护的状态、事件和预览，供网页读取 |
| 日志策略 | `car26/runtime_output.py` | work/debug输出策略；运行留档与终端诊断分开 |

并发关系：主线程跑Application和MCU通信；当前相机角色由相机线程处理；启用时雷达、陀螺仪各有读取线程；HMI服务及请求有线程。模块之间传结果与请求，不把同一串口或相机交给多个独立进程同时操作。

## 5. “任务阶段”和“视觉模式”分两层理解

### 5.1 外层：扫码与物块任务

```text
启动without-radar
  -> QR：打开二维码相机，解码
  -> QR_SENDING：有效原文生成四次发送动作，再flush
  -> 相机角色切换：先关闭并等待QR线程退出，再打开物块相机
  -> OBJECT：常规识别，并接受相应定位请求
```

二维码发送或flush失败不会正常交接；关闭旧相机超时也不能直接打开下一相机。主机写出成功不等于MCU已经收到。

Mission还保留旧full流程的WAIT_START、WAIT_SHOT、COLLECT兼容逻辑；当前默认无雷达配置不经过这些状态。本地雷达新测绘由`radar/survey.py`参与协调，也不能简单等同于旧三次shot流程。

### 5.2 内层：OBJECT里的不同视觉计算

| 视觉计算 | 输入/算法 | 结果流向 |
| --- | --- | --- |
| 常规物块识别 | YOLO BPU推理 → 类别映射 → 面积/重叠等过滤 | CameraFrame.detections → Application → 按类别物块合包0x71 |
| 标靶粗定位 | 同帧YOLO标靶几何及粗角滤波 | target_alpha及标靶二偏差 → 0x72，source=0 |
| 无雷达三物块精测α | 请求后一张有效帧，三个物块选dy最大者作下顶点，其余两点求α | disc_request_id/disc_alpha → 主线程按请求去重 → 一次0x61角度回复 |
| 标靶圆心精定位 | 当前配置trigger=command；请求通过种子等门控后，在相机线程暂停YOLO，使用C++圆定位 | focus_active/focus_delta/target_alpha → 0x72，source=1；结束后恢复YOLO |
| 圆盘外缘拟合 | 仅在所选method为outer_edge等对应场景；HSV/轮廓/可见弧椭圆拟合 | 圆心偏差或独立测试预览；不是无雷达material_angle算法 |

三物块角度请求缺目标或几何退化时不伪造0、不自动多帧重试。无雷达当前method为`material_angle`，独立object配置为`outer_edge`，因此`disc-test`画出圆心不等于验证了正式无雷达三物块α。

## 6. 一次结果怎样从相机传到MCU

以物块识别为例：

1. `camera/module.py`取得图像，按当前模式选择采集/算法处理尺度。
2. `camera/detector.py`调用检测后端；当前配置native_raw通过`native_bpu.py`加载BPU共享库和模型。
3. 模型输出按`classmap.py`绑定到业务类别，再由`processing.py`等处理筛选和几何结果。
4. 相机发布含序号、采集时间与结果的CameraFrame；不在图像函数里直接写MCU串口。
5. Application读取新帧，按序号去重、检查时效并确认当前任务阶段。
6. Communication选择协议格式，编码并完成串口写入；同时把诊断状态送入Telemetry。

```text
图像 -> 检测/几何 -> CameraFrame -> Application -> 协议编码 -> MCU UART
                         |              |
                         +----状态/预览-+-> Telemetry -> 浏览器
```

现有Detection.center为检测框整数中心，OpenCV轮廓矩则给面积质心，两者不能无意混换。采集尺寸、算法处理尺寸、网页尺寸与MCU坐标尺度也要分别核对，当前本地board配置的block/disc/target采集模式均为640×360；历史1080p描述不代表板端当前设置。

状态通知与业务数据不是同一种报文。0x60/0x61/0x62被用于识别状态，0x61还用于转盘定位相关结果，不能只看类型字节就推断字段；完整长度、逗号、单位和MCU解析见协议文档。

## 7. 文件目录与算法位置

```text
car26_new/
├── start.sh                       统一启动入口
├── service/car26-object.service   自启动模板
├── config/
│   ├── system.json                通用默认值
│   ├── board.json                 公共实机参数
│   ├── board-object.json          独立物块覆盖
│   └── disc.json                  圆盘外缘拟合参数
├── projects/
│   ├── without_radar/config/board.json 当前无雷达最终配置
│   └── with_radar/config/         雷达配置、route.json、obstacles.json
├── src/car26_system/
│   ├── package.xml/setup.py/setup.cfg ROS元数据及安装规则
│   ├── launch/car26.launch.py     可选ROS启动包装
│   └── car26/                    Python业务包
├── native/                       C++图像/几何核心
│   └── lib/                      板端构建的ARM共享库
├── assets/models/                模型、类别目录与哈希绑定
├── assets/calibration/           被配置引用的标定/参数资料
├── scripts/                      构建、启动保护、预览、标定工具
├── docs/                         架构、现场手册与OpenCV速查
├── tests/                        单元/模拟检查
├── simulation/                   独立仿真参考
├── artifacts/                    备份、差异和核对证据
└── build/install/log/            构建或运行生成目录
```

下面表中的camera路径相对于`src/car26_system/car26/`：

| 想理解/修改的功能 | 先看文件 | 下一层联系 |
| --- | --- | --- |
| 扫码及相机交接 | `camera/module.py`、`mission.py`、`application.py` | QR解码 → 发送动作 → 切换相机 |
| 推理与候选解码 | `camera/detector.py`、`camera/native_bpu.py` | `native/yolo_bpu_backend.cpp`包含`yolo_raw_decode.cpp`，加载assets模型 |
| 类别顺序/语义 | `camera/classmap.py` | classes.name与yolo11_x5.classes.json绑定模型，不可随意换索引 |
| 面积和重叠过滤 | `camera/processing.py` | 消费YOLO结果，参数来自合并后的camera_processing |
| 三物块单帧角度 | `camera/material_angle.py` | 相机请求/结果发布与Application一次回复 |
| 标靶几何/精定位 | `camera/focus.py`、`camera/angle_filter.py` | 粗角滤波；`native/target_focus.cpp`提供圆定位 |
| 圆盘外缘拟合 | `camera/disc.py` | `config/disc.json`及`native/disc_center.cpp` |
| 旧物块几何圆心方法 | `camera/material_disc.py` | 保留可选方法，不能据文件存在推断为当前启用 |
| 镜头校正 | `camera/lens.py`及scripts标定工具 | 当前无雷达undistort.enabled=false，缺有效标定，未自动启用 |
| 分辨率/相机模式 | `camera/modes.py`、`camera/module.py` | config中recognition_modes与设备实际支持情况 |
| 串口字段/打包 | `communication/protocol.py` | module.py负责设备I/O，Application负责调用时机 |
| 雷达测绘/规划 | `radar/survey.py`、`radar/geometry.py`、`gyro.py`、`navigation.py`、`planning.py` | 原生radar_geometry、场地文件和定位；核对部署范围 |

## 8. 配置继承：为什么改了参数没变化

```text
config/system.json
  -> config/board.json
       -> projects/without_radar/config/board.json
       -> projects/with_radar/config/board.json
       -> config/board-object.json
  -> CLI进一步覆盖运行模式、选择lighting profile
```

箭头表示后者继承前者并覆盖同名字段，不表示三个分项目同时加载。`start.sh`选其中一个最终配置，`config.py`递归合并。

例如当前无雷达light_unable：基础board参数为曝光50、亮度128、增益48；无雷达覆盖曝光60、亮度136，所以有效参数为60/136/48。只改基础曝光可能仍被无雷达文件覆盖；只改普通uvc_controls也可能被所选lighting profile覆盖。

`extends`按各自JSON所在目录寻找父文件；普通资源相对路径以**最终配置文件目录**解析。因此公共board使用`../assets/...`，分项目常用`../../../assets/...`。这也是共享模型、库只保存一份，而分项目路径不同的原因。

## 9. 哪些文件在何时生效

| 文件类型 | 实际生效时刻 | 修改后通常做什么 |
| --- | --- | --- |
| 外部JSON | 启动时读入，具体相机参数待相机打开/切模式应用 | 检查最终配置，重启；不自动热更新 |
| Python业务代码 | 新进程导入源码时 | 重启；按项目交付要求再build.sh更新ROS副本 |
| HMI的index.html | 当前源码版每次页面请求读取 | 刷新；安装副本另需构建更新 |
| native C++源码 | 编译时变成.so；新进程加载库后参与运行 | 先停程序、构建对应库，再重启 |
| BPU模型/类别绑定 | 检测器加载时 | 成套更换并校验，重启加载；不由colcon训练/生成 |
| start.sh/启动保护 | 下次启动执行时 | 重启入口；当前进程不自动换逻辑 |
| 项目内.service模板 | 安装到systemd实际位置并重载后 | install → daemon-reload → restart |
| setup.py等打包文件 | colcon构建/安装时 | build.sh；需要时重新source再用ROS入口 |
| docs/examples/opencv_helpers.py | 只有被复制/导入并调用才参与计算 | 当前只是独立示例，不会自动影响正式识别 |

`scripts/build.sh`负责ROS包构建，**不会替代**`build_bpu.sh`、`build_focus.sh`、`build_disc.sh`等原生库构建。当前systemd走源码入口，ROS安装副本位于install；修改install不能作为长期源码修改，重建可能覆盖它。

## 10. 当前分支与部署记录应怎样看

| 内容 | 当前本地及记录所能确认的边界 |
| --- | --- |
| 默认无雷达、先扫码再物块 | 当前start.sh与service源文件一致；最近部署记录记载恢复此服务，本轮未查实时运行状态 |
| 无雷达单帧三物块α | 2026-11-27部署记录记载已限定合入；不等于已完成MCU收包和物理精度验收 |
| 有雷达测绘、UART7陀螺仪与新规划 | 存在本地代码；记录明确新增功能未整体部署，不能整目录覆盖现役板端 |
| 镜头去畸变 | 本地有实现，默认关闭，缺有效内参；记录为未部署 |
| OpenCV通用小函数、改题推测 | docs下备赛参考，不在正式包自动安装或启动链中 |

理解和修改的建议顺序是：**确定启动任务 → 找最终配置 → 找Application调用时机 → 找camera具体算法 → 核对通信和坐标 → 选择构建/重启方式**。这样能判断问题属于参数、图像算法、任务流程还是通信，而不会只在某个OpenCV函数中反复调阈值。
