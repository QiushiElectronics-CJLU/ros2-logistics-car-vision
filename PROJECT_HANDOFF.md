# RDKx5 项目接手文档（供其他 AI 快速上手）

> **更新规则：本文件仅在用户明确要求时更新。** 不随项目代码、文档、记忆的日常变化自动更新，内容可能滞后于现状；重要结论请以板端实际为准。
> 最近更新：2026-10-25（新增第 8 节：数据集标注任务）

## 1. 项目是什么

appli —— RDK X5 智能搬运视觉系统（比赛项目 26GongChuan）。ROS2 / TROS Humble，运行在 D-Robotics RDK X5 板端。职责划分：下位机负责云台与运动；视觉侧负责采图、识别、串口输出。主线流程：障碍预扫描 → 二维码 → 物块检测。

## 2. 环境拓扑与访问

**板端（唯一权威运行环境）**
- 设备：D-Robotics RDK X5 V1.0，boardOS 3.4.1，hostname 约为 ubuntu。
- 地址：`root@192.168.137.14`（板子连用户 Windows 电脑的热点，网段 192.168.137.x、网关 137.1；IP 随热点分配会变，连不上先在本机查 `arp -a`）。
- 凭据：root 密码为默认 `root/root`；本机 `~/.ssh/id_ed25519` 公钥已装入板端 `/root/.ssh/authorized_keys`，免密直连可用。
- 注意：板端 `/tmp` 是内存盘、重启即清空，传文件放 `/root/` 等持久区；ssh 偶尔瞬时超时，先重试再下结论。
- 项目目录：`/root/Monthwu/GongChuang_vision_26`（`/root/Monthwu/` 下只有它）。`/root/AmorFati` 是另一个独立目录，勿动。
- 板端 git：全新 snapshot 仓库，单提交 `aa60858 "snapshot: GongChuang_vision_26 @ f617b7d"`，remote origin = `https://github.com/MonthWU/The-competition.git`。

**本机（Windows）**
- 工作区：`D:\AIworkplace\RDKx5\GongChuan_vision2026`；根目录有 `AGENTS.md`（协作规则入口）。
- `appli/` 是本地镜像（旧完整 git 历史，分支 GongChuang_vision_26），**可能落后于板端**，且板端已无旧历史——两边对不上时以板端为准。
- `artifacts/` 内有模型归档、SD 卡抢救脚本等杂项。
- WSL Ubuntu-22.04 用于 SD 卡救援（次要，默认用户 ubuntu22wu）。

**背景：板端在 2026-10-07 之后被重置过**（SSH host key 变了、authorized_keys 清空、`/etc/systemd` 里所有 appli 服务消失、旧 `/root/dev_ws` 不复存在）。当前板端环境是 2026-10-11 重建后的状态。

## 3. 当前状态与已知问题（接手先看）

- 板端 `/etc/systemd` **没有任何 appli 服务**，开机自启需重建（历史上曾用 appli-simple.service 走简化流程，重建时可参考本地镜像 `service/` 目录）。
- `README.md`、`service/appli.sh`、`service/appli.service` 中硬编码旧路径 `/root/dev_ws/appli`，需统一更新为 `/root/Monthwu/GongChuang_vision_26`；`start_all.sh`/`start_simple.sh` 用 BASH_SOURCE 自适应，无需改。
- 录屏 dumper 默认关闭（`obj_vid_dumper.py` 的 `enable_video_dump` 开关）。
- 障碍预扫描是否启用由 `framework/school_profile.json` 的 `object_scan_enabled` 控制。
- 板端 `docs/` 内还有：CURRENT_ISSUES.md（P1/P2 问题登记）、TODO.md、SCHOOL_RUNBOOK.md（现场手册，含 [skip] 帧说明）、DEVELOPMENT_HISTORY.md、MODEL_EXPORT_FORMAT_ISSUE.md、verification/。

## 4. 视觉方案与模型

- 现役物块模型：`dnn/yolo11_x5.bin`（md5 `23788c0b`，内部名 best_bayese_640x640_nv12，NV12 640×640 输入、9 类，按路径加载、无需改 task json；同目录有 .bak-20261005 备份）。
- 现役障碍物模型：`framework/dnn/yolo11_x5_obstacle.bin`（md5 `6e657d2b`，1 类 block，NV12 640×640；有两个 .bak 备份）。
- 换模型标准流程：scp 到 /root/（勿放 /tmp）→ md5 → `hrt_model_exec model_info` 对比规格 → 备份 .bak-日期 → 覆盖 → 重启服务。
- **2026-10-11 起视觉方案切换**：雷达 + 物块检查相机 + 二维码检查相机，相机型号也会变（具体型号/雷达规格待用户提供）。现有模型基于旧相机成像，换相机后大概率需要重训/适配。标靶条规格（如涉及）：580×150mm 条带、Φ=48 六环、线宽 1.5mm。

## 5. 项目结构速览（板端 car26_ws）

| 目录 | 职责 |
| --- | --- |
| framework/ | 障碍预扫描与任务调度框架（prescan_main、obs_dnn、obstacle_detector/locator、path_planner、road_judge、mission_dispatcher、serial_protocol 等） |
| obj_detect/ | 物块检测 ROS2 包（obj_camd 相机、obj_dnn 推理、obj_serial 串口、obj_vid_dumper、target_area_filter） |
| qrc_hobot_usb_cam/ | 二维码检查相机 USB 驱动包 |
| qrc_skandier/ | 二维码识别/转发服务（含 flaskr web） |
| dnn/、framework/dnn/ | 物块/障碍物模型与 task json |
| launch/ | run_all.launch.py（全流程）、run_qr_only.launch.py（二维码优先） |
| scripts/ | start_common.sh（公共启动逻辑）、stop_project.py |
| service/ | appli.service、appli.sh（systemd 单元，未安装） |
| gpio_shutdown/ | GPIO 关机守护 |
| tools/ | build_package.sh、verify_full_flow.py、verify_flow_guards.py 等 |
| webapp/ | opencv_web_tuner.py 调参工具 |
| docs/ | architecture.md / database.md / deployment.md 等（见下节） |

## 6. AI 协作规则（必须遵守）

文档三件套（在板端项目 `docs/`，本地工作区根 AGENTS.md 是入口）：
- **architecture.md** — 理解层：项目整体分析，接手任务先读它定位改动点（含"需求→文件"定位表和已知问题）。
- **database.md** — 执行层：AI 各阶段权限/步骤/方式。核心红线：①每次修改后**允许编译检查语法错误**，**禁止自行启动运行验证效果**；②板端改文件/启动服务/拉链路**必须先征得用户确认**；③效果验证由用户自己做，AI 只做静态检查和结果分析；④可调用用户**明确指出**的现成数据（如板上图片）检查模型，用户没指定的默认不可用。
- **deployment.md** — 交付层：ROS2 构建要求 + 启动脚本管理登记表（AI 新增任何启动脚本必须回表登记）+ 部署流程清单。

其他约定：
- 板端是权威环境，一切结论以板端实际为准；本地镜像可能落后。
- git：push 默认指 GitHub（远端 gh），需用户开代理（本机直连 github 不通）；板端项目是新 snapshot 仓库，别把本地旧历史乱推。
- 板端文件放持久区，勿用 /tmp。

## 7. 继续深入

按顺序读：板端 `docs/architecture.md` → `docs/database.md` → `docs/deployment.md` → `docs/TODO.md`、`docs/CURRENT_ISSUES.md`；需要历史脉络时看板端 `docs/DEVELOPMENT_HISTORY.md` 与本地镜像 `appli/` 的完整 git 历史。

## 8. 数据集标注任务（2026-10-24 起，本地进行中）

与板端 appli 无关的本地任务：为重训物块模型准备数据集
`datasets/uservideo-frames-5e10c57e/`（18 个视频抽帧 1620 张，X-AnyLabeling JSON）。

- **接手必读**：`datasets/uservideo-frames-5e10c57e/refine_progress.md`
  （进度批次表 + 给接手 AI 的操作清单 + 已知坑，随任务进展持续更新）。
- 现状：5/18 前缀 222 帧纯人工完成；其余 1398 帧由自训 yolo11n
  （tmp/runs_block/v3/weights/best.pt，mAP50=0.899）推理预标注，待逐帧人工目检修正。
- 用户关键指示：被遮挡的标靶不作标注（强化物块识别）；标注流程为
  人工标种子帧 → 自训小 YOLO → 推理大数据集 → 人工修正。
- 训练环境：RTX 5070（torch 2.11.0+cu128）+ ultralytics 8.4.101，GPU 训练约 10 分钟。
