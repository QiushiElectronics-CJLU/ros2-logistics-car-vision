## 2026-11-26 仅有雷达版圆盘拟合已部署及过期历史清理

用户最终明确只给有雷达版恢复圆盘拟合，不部署完整雷达新功能。板端仅替换两个共享圆盘接口源码，给现有有雷达配置增加method=outer_edge及新增两项回归。无雷达/独立物块配置、圆盘测试入口、模型、原生库、相机参数和开机服务参数保持原状。ROS2构建通过，35份安装文件与源码一致，66份受保护文件哈希不变。板端226项检查无跳过，新增两项通过，原有11个分辨率断言失败与部署前相同，无新失败。原without-radar debug light_unable服务已恢复，enabled保持、NRestarts=0、帧持续更新。有雷达原RADAR_DEVICE_REQUIRED配置缺项保持，未启动有雷达设备或验收MCU闭环。

按实际mtime超过24小时清理本项目测试产物、日志、docs/history及专属归档，保留源码tests、扫码依赖、在用日志/运行锁和本次备份。删除8485个文件，共5478611507字节。备份：/root/Monthwu_archive/RDK_CJLU_V27_radar_disc_20261126_27c23ca5/project_before.tar.gz；SHA256：a997667bf612de3d233ab4eede8426db04c45da2092f4888946c934da4809fb4。清单、命令和验证见本地artifacts/radar_disc_deploy_20261126。此前关于无雷达的“本地恢复”记录不代表已部署到板端。

# 构建与交付

2026-11-26新增纯构建脚本`scripts/build_radar.sh`，先生成ARM的native/lib/libcar26_radar_geometry.so，再执行父项目scripts/build.sh。本地Windows DLL只用于人工数据测试，不传板端。同步范围及用户已确认的接口见[RADAR_SURVEY.md](RADAR_SURVEY.md)。新的航向来源为同进程UART7陀螺仪，不再要求navigation.pose_file提供航向；旧file模式仅保留兼容。雷达安装平移按用户要求忽略；地图、起点近似和初始朝左方向已确认，陀螺仪安装符号及实际定位效果仍待动态验收。

与父项目共同交付src、assets、native、scripts、config和projects，避免只复制本目录导致共享引用失效。ROS2包及原生库在父项目构建，详见../../../docs/deployment.md。

入口：在父项目根目录执行 `./start.sh with-radar [work|debug] [light_enable|light_unable] [--check|--check-files]`，默认work。配置检查不打开设备。当前雷达UART1和陀螺仪UART7接线参数沿用项目记录，坐标、编号及近似起点按本轮用户确认配置。障碍物格号按新0x59协议发送，规划路线不向MCU发送，物块和标靶继续沿用公共实现。本轮未部署、未启动实机；首次部署须在板端构建原生库、ROS2包并核对设备与安装副本，再按对应授权进行传感器及比赛闭环验收。
