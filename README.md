> 本仓库为【比赛复盘】用途。开发主仓库：https://github.com/MonthWU/The-competition

# GongChuan_vision2026

2026-11-22本地工作区已由26GongChuan_vision迁移改名为GongChuan_vision2026。当前修改的源码仍在car26_new/；内部目录名及板端/root/Monthwu/GongChuang_vision_26未改。当前开发先读car26_new/AGENTS.md及其docs/，下文旧入口说明保留供参考。

RDK X5 26工创视觉项目。本地appli/为现役板端项目的源码镜像；car26_new/为保留的新架构源码，仿真、模型、记录与历史资料保持各自目录。

板端目标目录：/root/Monthwu/GongChuang_vision_26。

三个Bash入口（在Linux/TROS环境使用）：

```bash
bash start.sh
bash start_no_radar.sh
bash start_coloritems.sh
```

正常入口启动真实C1扫描及现有障碍预扫描、二维码、物块流程；不开雷达入口进入二维码与物块流程；coloritems只运行物块识别。三个入口均支持--check，不启动设备。

详细设备、流程与边界见[启动说明](appli/docs/STARTUP.md)。本次迁移实际完成状态见[任务记录](artifacts/structure_20261114/RESULT.md)。
