# 断网现场：修改、构建、自启动与文件架构

配套[当前项目架构理解指南](PROJECT_ARCHITECTURE_GUIDE.md)用图和业务例子说明各模块、文件与配置的联系。

核对日期：2026-11-28。依据当前本地 `car26_new` 源码及最新部署记录。此次 SSH 连接旧 IP 超时，未读取板端当前文件，未执行板端构建或设备启停。本地有雷达测绘、镜头去畸变等功能不等于已部署。

**下面的 Bash 命令供比赛时在板端执行，不是本次执行记录。** 除 Windows 连接命令外，都在 RDK 的 Linux 终端执行；可通过 SSH、串口终端或板端接屏键盘进入。无互联网仍可通过本地网络 SSH，但编译器、库、模型需事先备齐。

## 1. 先记住这几个结论

- 板端项目根：`/root/Monthwu/GongChuang_vision_26`。
- Windows 当前源项目：`D:\AIworkplace\RDKx5\GongChuan_vision2026\car26_new`。修改 Windows 文件后，必须把对应文件传到板端才会生效。
- 使用这个源项目的 `start.sh`；Windows 工作区外层还有一个旧 `start.sh`，它指向旧 `appli`，不要混用。
- 当前入口直接运行 `src/car26_system/car26` 内的 Python，不通过 ROS 安装目录启动。Python 修改后需重启进程；外部 JSON 修改后需重新加载，现场统一用重启。
- C++ 必须重新生成对应 ARM `.so` 后重启；`scripts/build.sh` 只做 ROS 包构建，不自动构建这些 `.so`。
- 项目要求源码交付后维护 ROS 安装副本，所以改 Python/HTML/launch/打包配置时还应执行 `bash scripts/build.sh`。这与直接源码启动的生效机制是两件事。
- 当前服务源文件：`start.sh without-radar debug light_unable`，即先扫码再物块、提供网页、使用不补光相机参数档；`light_unable` 不控制灯的供电。
- 当前无雷达 `0x61` 精定位已部署记录为单帧三物块求 α；独立 `disc-test` 仍为圆盘外缘拟合，两者不是同一条业务流程。

## 2. 常用启动、停止和检查

先进入目录：

```bash
cd /root/Monthwu/GongChuang_vision_26
```

只检查，不打开设备，不停止已有任务：

```bash
bash start.sh --help
bash start.sh without-radar debug light_unable --check
bash start.sh without-radar debug light_unable --check-files
```

`--check` 检查配置；`--check-files` 还检查配置引用的路径是否存在，不证明设备可采图、库的 ABI 兼容或 MCU 收包正确。

按需选择下面**一条**手动启动命令：

```bash
# 正常比赛：扫码 -> 物块，含既有下位机交互
bash start.sh without-radar work light_unable

# 同一流程，显示诊断和网页预览
bash start.sh without-radar debug light_unable

# 跳过扫码，直接物块和既有定位流程
bash start.sh object debug light_unable

# 只测试二维码，不发 UART，最多一小时
bash start.sh qr-test debug

# 只测试圆盘外缘拟合，不发 UART；这里的 --config 是圆盘算法参数文件
bash start.sh disc-test debug light_unable --maximum-seconds 60
```

前台手动程序按 `Ctrl+C` 停止。当前启动保护会先停止本项目其它服务和旧进程；手动启动接管服务后，自启 enabled 状态保留，但服务不会在手动程序退出后自动恢复。需要恢复时：

```bash
systemctl start car26-object.service
```

`work` 不提供 Web，且禁止录像；`debug` 提供配置允许的 Web，录像还取决于配置开关。debug 成功启动后打印实际预览地址，默认端口 8080。

有雷达入口是 `bash start.sh with-radar debug light_unable`，但当前本地雷达新增功能与板端版本存在差异，不能直接当成现役比赛方案。先核对板端雷达设备、原生库、场地/外参/陀螺仪配置及已部署范围。

## 3. 改某个文件后要做什么

| 改动 | 编译/构建 | 生效步骤 |
| --- | --- | --- |
| 外部 `config/*.json`、分项目 `config/*.json` | 通常不需要 | 检查最终配置，重启应用 |
| `.py` 业务代码、`scripts/*.py` | Python 不需编译成可执行文件；维护 ROS 副本时运行 `build.sh` | 重启应用 |
| `hmi/index.html` | 源码启动无需编译；ROS 安装副本需 `build.sh` | 当前源码版每次 HTTP 请求读取文件，刷新页面即可；涉及后台接口则重启 |
| `native/*.cpp` | 先构建相应 `.so`；再按交付要求 `build.sh` | 新进程重新加载 `.so` |
| `launch/car26.launch.py`、`setup.py`、`setup.cfg`、`package.xml` | `build.sh` | 重新 source 安装环境，再重启相应 ROS 启动；当前 systemd 不走 launch |
| `start.sh`、启动保护脚本 | 不需 ROS/C++ 编译 | 下次启动使用新脚本；当前已运行进程不变 |
| 项目 `service/car26-object.service` | 不需要构建 | 安装到 `/etc/systemd/system`，daemon-reload，再 restart |
| `/etc/systemd/system/...` 下实际 unit 或 drop-in | 不需要构建 | daemon-reload，再 restart |
| 模型 `.bin`、类别名、类别映射与标定 JSON | 通常不需 ROS 构建 | 保持配套关系，重新启动/加载模型；模型规格或后端改变可能需要改源码 |
| `docs`、`tests`、`artifacts` | 不改变比赛运行行为 | 文档供查阅，测试需单独运行 |

### 3.1 改 Python 业务逻辑：完整流程

比赛时先退出前台手动程序，再执行；停止服务不会停止独立手动程序。

```bash
cd /root/Monthwu/GongChuang_vision_26
systemctl stop car26-object.service

# 在此编辑源文件。编译检查只检查语法，不启动设备。
python3 -m compileall -q src scripts
bash scripts/build.sh
bash start.sh without-radar debug light_unable --check-files
```

每一步成功才进入下一步；失败时先查看报错，不继续启动。通过后选择恢复服务：

```bash
systemctl start car26-object.service
systemctl status car26-object.service --no-pager -l
journalctl -u car26-object.service -n 80 --no-pager
```

`build.sh` 内部已经 `source /opt/tros/humble/setup.bash` 并执行 `colcon build --packages-select car26_system`。它不会自动重启应用。若现场仅修改源码并使用 `start.sh` 验证，重启就能加载 Python；正式交付仍按项目要求更新 ROS 安装副本。

### 3.2 改 C++：只编改过的库

先退出手动程序、停止服务，编辑后按表选择命令，不需要每次全部重编。

| 修改文件 | 构建命令 | 生成文件（均在 `native/lib/`） |
| --- | --- | --- |
| `native/yolo_bpu_backend.cpp` 或它包含的 `native/yolo_raw_decode.cpp` | `bash scripts/build_bpu.sh` | `libcar26_bpu.so` |
| `native/yolo_candidates.cpp` | `bash scripts/build_candidates.sh` | `libcar26_candidates.so` |
| `native/target_focus.cpp` | `bash scripts/build_focus.sh` | `libcar26_focus.so` |
| `native/disc_center.cpp` | `bash scripts/build_disc.sh` | `libcar26_disc.so` |
| `native/radar_geometry.cpp` | `bash scripts/build_radar.sh` | `libcar26_radar_geometry.so`，本地雷达新增功能需核对部署范围 |

例如改了标靶圆定位核心：

```bash
cd /root/Monthwu/GongChuang_vision_26
systemctl stop car26-object.service
bash scripts/build_focus.sh
bash scripts/build.sh
bash start.sh without-radar debug light_unable --check-files
systemctl start car26-object.service
```

不要把 Windows/WSL x86 编译的库复制到 ARM 板使用；不要在进程正加载 `.so` 时直接覆盖它。先停程序再编译。

### 3.3 只改曝光、置信度、ROI 或算法参数

```bash
cd /root/Monthwu/GongChuang_vision_26
systemctl stop car26-object.service
# 编辑实际生效的配置文件
bash start.sh without-radar debug light_unable --check
bash start.sh without-radar debug light_unable --check-files
systemctl start car26-object.service
```

不必运行 colcon 或 g++。参数在新应用读取配置后进入内存；相机 UVC 参数在打开对应相机/切模式时应用，不会因为保存 JSON 就实时改变当前画面。

常见修改位置：

| 需求 | 文件及字段 |
| --- | --- |
| 物块/标靶 YOLO 置信度 | `config/system.json` → `models.object.score_threshold`，本地当前 0.7 |
| NMS 阈值 | 同上 → `models.object.nms_threshold`，本地当前 0.45 |
| 无雷达、不补光曝光/亮度 | `projects/without_radar/config/board.json` → `cameras.object.lighting_profiles.light_unable`，本地曝光60、亮度136，增益48继承基础配置 |
| 公共相机设备、物块分辨率、补光档 | `config/board.json` → `cameras`；注意分项目覆盖及 `recognition_modes` 优先级 |
| 二维码采集帧率 | `config/system.json` → `cameras.qr.fps`，本地当前240；网页帧率是另一项 |
| 二维码 ROI | `config/board.json` → `cameras.qr.roi`，null 为全帧 |
| 物块 ROI、最小面积 | `config/system.json` → `camera_processing.block_roi` / `minimum_area_px` |
| 标靶圆定位参数 | `target_focus`；底层算法在 `native/target_focus.cpp` |
| 圆盘外缘拟合参数 | `config/disc.json`，只影响使用外缘拟合的方法，不替代无雷达三物块α配置 |
| 无雷达三物块α阈值 | 无雷达 `board.json` → `disc_centering.angle` |
| 网页端口、预览帧率 | `config/system.json` → `hmi.port` / `preview_fps`；work仍不启用HMI |

当前源码没有通用“改文件自动热更新”机制。HTML 请求时读取是一个明确例外。

### 3.4 改了仍无变化：查路径、覆盖与缓存

```bash
systemctl cat car26-object.service
systemctl show car26-object.service -p ExecStart -p FragmentPath -p DropInPaths
```

确认实际运行的是新项目和预期任务；JSON 子配置同名字段优先；light_unable 启动选项会选该档参数，单改普通 `uvc_controls` 可能被档位覆盖。`--check` 输出最终生效的物块 UVC 参数。

若只有 **ROS 安装副本** 没更新，项目记录中过板端离线时钟导致旧文件时间更“新”、增量安装沿用旧内容。先对照实际文件内容；不要一上来删整个工作区。必要时停止程序，把本包缓存移动到项目外的备份，再构建：

```bash
cd /root/Monthwu/GongChuang_vision_26
systemctl stop car26-object.service
backup_dir="$(mktemp -d /root/car26-build-cache.XXXXXX)"
if [ -d build/car26_system ]; then mv build/car26_system "$backup_dir/build-car26_system"; fi
if [ -d install/car26_system ]; then mv install/car26_system "$backup_dir/install-car26_system"; fi
bash scripts/build.sh
```

这适用于当前默认的隔离安装布局；不是每次构建的必做步骤。构建失败时保留备份与日志，修复后再恢复运行。

## 4. 修改自启动

### 4.1 修改开机启动任务或模式

先看实际 unit，包括所有覆盖文件：

```bash
systemctl cat car26-object.service
systemctl show car26-object.service -p FragmentPath -p DropInPaths
```

编辑项目内 `service/car26-object.service`，例如用现场已经熟悉的 `vi`：

```bash
cd /root/Monthwu/GongChuang_vision_26
vi service/car26-object.service
```

`ExecStart=` 按需要选一条完整命令：

```ini
# 先扫码，再物块；debug 网页，不补光参数档（当前源文件）
ExecStart=/root/Monthwu/GongChuang_vision_26/start.sh without-radar debug light_unable

# 同样业务，用work，关闭网页并禁止录像
ExecStart=/root/Monthwu/GongChuang_vision_26/start.sh without-radar work light_unable

# 跳过扫码直接物块
ExecStart=/root/Monthwu/GongChuang_vision_26/start.sh object debug light_unable
```

普通 unit 的 `[Service]` 中只保留一条 `ExecStart=`。要选择补光档，将最后一个参数改为 `light_enable`。

保存后执行：

```bash
systemctl stop car26-object.service
install -m 644 service/car26-object.service /etc/systemd/system/car26-object.service
systemd-analyze verify /etc/systemd/system/car26-object.service
systemctl daemon-reload
systemctl enable car26-object.service
systemctl restart car26-object.service
systemctl status car26-object.service --no-pager -l
journalctl -u car26-object.service -n 80 --no-pager
```

`install` 才把项目模板复制到 systemd 实际位置。`daemon-reload` 让 systemd 重读服务定义，不重启 Python；`restart` 才运行新命令。已有 enabled 时，无需重复 enable，但首次安装需要。

若 `systemctl cat` 显示 drop-in 中另有 `ExecStart`，它会覆盖主 unit。编辑那个明确的覆盖文件，或与现场维护者确认后移除对应覆盖；不要批量清理未知 drop-in。drop-in 重设命令要先写空行 `ExecStart=`，再写新值：

```ini
[Service]
ExecStart=
ExecStart=/root/Monthwu/GongChuang_vision_26/start.sh without-radar work light_unable
```

### 4.2 常用 systemd 命令

| 命令 | 实际作用 |
| --- | --- |
| `systemctl start car26-object.service` | 现在启动，若已经运行则不重新加载代码 |
| `systemctl stop car26-object.service` | 现在停止，保留下次开机自启设置 |
| `systemctl restart car26-object.service` | 立即停止并重新运行，任务阶段会从头开始 |
| `systemctl enable car26-object.service` | 设置以后开机自启，不立即启动 |
| `systemctl enable --now car26-object.service` | 设置自启并立即启动 |
| `systemctl disable car26-object.service` | 取消以后开机自启，不停止当前程序 |
| `systemctl disable --now car26-object.service` | 取消自启并立即停止 |
| `systemctl is-enabled car26-object.service` | 查开机启用状态 |
| `systemctl is-active car26-object.service` | 查现在是否运行 |
| `journalctl -u car26-object.service -f` | 跟踪日志；Ctrl+C只退出日志查看 |

当前策略 `Restart=on-failure`、`RestartSec=5`：异常退出5秒后重试；手动 stop 或正常退出0不会自动重试。改 `start.sh` 或业务 JSON 不需要 daemon-reload；只需重启应用。改 unit 才需要 daemon-reload。

## 5. 文件架构、作用、生效时刻与联系

下面树以 `car26_new` 为根；板端部署时这些内容直接位于 `/root/Monthwu/GongChuang_vision_26`，不再额外套一层 car26_new。

```text
car26_new/
├── start.sh                     统一启动入口
├── service/car26-object.service 自启动模板
├── config/                      基础、板端、独立物块、圆盘参数
├── projects/
│   ├── without_radar/config/board.json 无雷达最终配置
│   └── with_radar/config/       有雷达配置、路线和障碍场地
├── src/car26_system/
│   ├── package.xml / setup.py / setup.cfg ROS包元数据和安装规则
│   ├── launch/car26.launch.py   可选ROS启动包装
│   └── car26/
│       ├── __main__.py / cli.py 命令行、配置检查、运行模式
│       ├── config.py            配置继承、校验、档位选择
│       ├── application.py       创建和协调各模块、资源生命周期
│       ├── mission.py           任务状态机
│       ├── types.py / telemetry.py 结果结构、状态和预览快照
│       ├── camera/              扫码、YOLO、圆盘/标靶定位
│       ├── communication/       MCU串口与报文编解码
│       ├── radar/              雷达扫描、解析、聚类/测绘
│       ├── hmi/                网页服务及index.html
│       └── mapping.py / planning.py / navigation.py / gyro.py
├── native/                      C++核心源码
│   └── lib/                     板端编译出的ARM共享库
├── assets/
│   ├── models/                  BPU模型、类别顺序及哈希绑定
│   ├── calibration/             ROI/标定/颜色参数资料
│   └── manifest.json           资产来源和完整性记录
├── scripts/                     启动保护、构建、独立预览和标定工具
├── tests/                       单元及模拟检查，不自动参与比赛
├── docs/                        使用、架构、权限、部署、协议文档
├── simulation/                  独立仿真参考
├── artifacts/                   备份、差异、检查证据
└── build/ install/ log/         板端构建/运行后生成的目录
```

### 5.1 入口之间的关系

```text
开机 -> systemd 实际unit /etc/systemd/system/car26-object.service
                  |
手动 Bash --------+-> start.sh
                       -> 设置PYTHONPATH到src/car26_system
                       -> start_guard.py（真实运行才清理旧实例）
                       -> python3 -m car26 --config 最终配置
                       -> cli.py -> application.py -> 四模块与任务状态机

build.sh -> colcon -> build/和install/中的ROS包副本
ROS launch -> install/里的car26可执行入口 -> 同一业务代码的安装副本
```

这是一套 Python 应用的四模块，当前 launch 文件明确不创建 ROS 节点；不要用“分别重启三个 ROS 节点”理解当前服务。

### 5.2 四模块业务联系

| 模块/文件 | 作用与联系 | 生效时刻 |
| --- | --- | --- |
| `camera/module.py` | 管理相机、角色切换和模式；调用detector/processing/focus/disc等 | 重启Python后使用新代码 |
| `camera/detector.py`、`native_bpu.py` | 加载BPU模型，调用原生推理，解码筛选框 | Python重启；模型在物块阶段加载 |
| `camera/processing.py`、`classmap.py` | 过滤、类别语义及控制结果 | 重启Python |
| `camera/material_angle.py` | 无雷达单帧三物块α计算 | 重启Python；还受无雷达最终配置选法控制 |
| `camera/focus.py`、`disc.py` | Python接口调用对应C++圆定位核心 | Python改动重启；C++改动先编库再重启 |
| `communication/module.py`、`protocol.py` | UART所有权、命令和报文；读取视觉结果发送给MCU | 重启Python；若改格式，MCU解析需同步 |
| `radar/`、`gyro.py` | 读取C1/陀螺仪并向测绘/规划提供输入 | 重启；取决于所选配置与板端已部署功能 |
| `mapping.py`、`planning.py`、`navigation.py` | 场地映射、路线搜索与更新 | 重启；无雷达版关闭此链 |
| `hmi/module.py`、`telemetry.py` | 将模块快照呈现为状态API与画面 | Python重启；debug且HMI启用才提供 |
| `hmi/index.html` | 浏览器布局、JS与展示逻辑，读取API | 源码入口下刷新网页；ROS副本需先更新安装文件 |
| `native/*.cpp` → `native/lib/*.so` | 耗时推理/几何核心，通过ctypes被Python调用 | 编译生成库后，由新进程加载 |

### 5.3 配置继承与优先级

```text
config/system.json                 通用默认值
    -> config/board.json           实机设备与公共相机参数覆盖
        -> projects/without_radar/config/board.json 无雷达覆盖
        -> projects/with_radar/config/board.json    有雷达覆盖
        -> config/board-object.json                独立物块覆盖
    -> 启动参数work/debug、light_enable/light_unable进一步选档
```

这是按字典逐层递归合并：子配置同名字段优先，未写的字段继承父配置。`extends` 相对当前配置文件寻找；合并后的普通资源相对路径则以**最终配置文件所在目录**解析。因此分项目模型路径是 `../../../assets/...`，公共board配置是 `../assets/...`，不能随意互抄。

| 文件 | 作用 | 生效时刻/联系 |
| --- | --- | --- |
| `config/system.json` | 通用模型/阈值、通信、HMI、算法默认项 | 应用读取配置时；会被board和分项目覆盖 |
| `config/board.json` | 实机设备、公共相机模式和档位、定位开关 | 应用启动读取，设备参数待对应相机打开时应用 |
| 无雷达 `board.json` | 当前正式无雷达模式与特有参数 | `without-radar`选它；不影响独立object入口的专属覆盖 |
| `config/board-object.json` | 跳过扫码、独立物块测试 | `object`及disc预览读取 |
| `config/disc.json` | 外缘拟合算法参数 | 使用该算法的构造/加载时；重启最稳妥 |
| 有雷达 `route.json`、`obstacles.json` | 路网/场地与障碍规则 | 有雷达相关链加载；本地与板端功能需分别确认 |
| `assets/models/yolo11_x5.bin` | BPU推理权重 | 模型实例加载时；不是可由colcon生成的文件 |
| `classes.name`、`yolo11_x5.classes.json` | 输出索引、语义、模型哈希绑定 | 加载检测器时；与模型成套维护 |
| `assets/calibration/*` | 被配置引用的几何、颜色或镜头参数 | 仅在代码引用且功能启用时生效；文件存在不等于启用 |
| `setup.py`等 | 决定安装哪些Python包/页面/launch入口 | ROS构建/安装时生效，不安装系统服务或外部模型 |
| `service/*.service` | 自启动模板 | 安装并daemon-reload后成为服务定义，再次启动执行 |
| `docs/`、AGENTS | 说明与协作约束 | 人工/AI查阅时，不是业务运行配置 |

## 6. 比赛前备齐，现场排错

赛前实际离线试一次构建，准备 Python3、numpy、OpenCV及开发包、pyserial、二维码依赖、g++、pkg-config、TROS Humble、colcon、hbDNN头文件及库、配套模型和ARM共享库。`build.sh`及各原生构建脚本本身不下载依赖；缺依赖时断网现场不能依靠pip/apt补齐。

只读排查示例：

```bash
systemctl status car26-object.service --no-pager -l
journalctl -u car26-object.service -n 100 --no-pager
df -h
ls -l /dev/v4l/by-id/
ls -l /dev/ttyS2
ss -ltnp 'sport = :8080'
```

- `ModuleNotFoundError`：查是否从正确项目start.sh进入、PYTHONPATH和依赖是否齐备。
- `.so`找不到：查最终配置解析出的库路径及是否构建；架构/符号错误时核对ARM库及C接口。
- 改C++无变化：确认编译的是对应脚本、运行配置指向新库，且进程已重启。
- 相机/端口被占用：查是否另开旧程序或其它项目；不要用`pkill python`批量杀进程。
- work看不到网页：切debug才提供HMI；服务日志中查实际预览地址。
- 重启后又扫码：without-radar每次新进程都从扫码阶段开始，这是当前入口规则。

本次实际执行的只读调查命令另见 `../artifacts/offline_guide_20261128/COMMANDS.md`，不要与本手册操作示例混淆。
