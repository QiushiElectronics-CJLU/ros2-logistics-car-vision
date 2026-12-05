# 项目协作规则（2026-10-11 用户制定；2026-10-28 增补子项目架构）

## 子项目划分与工作文件夹边界（2026-10-28 用户制定）

RDK 相关工作划分为四个子项目，各自独立工作文件夹。**以后子项目的修改不得超出对应工作文件夹**；跨子项目只允许读取数据，不允许写入或修改。

| 子项目 | 本地工作文件夹 | 板端/权威环境 |
| --- | --- | --- |
| RDK-26工创小车（本文件夹） | `D:\AIworkplace\RDKx5\GongChuan_vision2026` | 板端 `/root/Monthwu/GongChuang_vision_26`（权威） |
| RDK-YOLO训练网页程序 | `D:\AIworkplace\RDKx5\RDK_YOLO_Web` | 纯本地（数据集从 RDK_YOLO_Label 只读引用） |
| X-AnyLabeling-YOLO模型AI标注 | `D:\AIworkplace\RDKx5\RDK_YOLO_Label` | 纯本地 |
| RDK-26H题小车 | `D:\AIworkplace\RDKx5\26H_vision` | 板端 `/root/Monthwu/ball26_ws`（权威） |

每个子项目文件夹内有各自的 AGENTS.md 与协作文档，子项目任务先读对应文件夹内的文档。本文件夹（RDKx5 根目录）即 26工创工作区：appli/（本地镜像）、car26_new/（新架构重写）、artifacts/、runs/、weights/、obstacle_roi_fit/、ultralytics-8.3.163/ 等均属 26工创。

## 26工创三阶段文档

AI 完成任务按三个阶段依次对照以下文档：

1. **理解与定位**（任务开始，先读）：`architecture.md` —— 项目整体分析，快速定位需要修改的地方。
2. **执行权限与步骤**（干活全程，遵守）：`database.md` —— AI 各阶段拥有的权限、步骤与方式。
3. **构建与交付**（收尾，按此执行）：`deployment.md` —— ROS2 包构建要求与启动脚本管理。

项目本体在板端 `/root/Monthwu/GongChuang_vision_26`（权威环境），上述三个文档位于项目的 `docs/` 目录（板端与本地均为权威内容以板端为准）。板端文件操作前先确认 ssh 可达（`root@192.168.137.14`，IP 变化时查 `arp -a`）。

## 新增规则（2026-10-14 用户制定）

AI 每次操作完成后，如果过程中使用了命令操作（除"修改代码"以外的 cmd、shell、bash 等命令，尤其是 git 相关、ros 相关、设备相关命令），必须把实际执行的命令打印给用户，供用户自行检查是否有问题并学习。打印命令清单时无需包含 `sleep` 等等待命令，也无需包含 ssh 相关命令。

