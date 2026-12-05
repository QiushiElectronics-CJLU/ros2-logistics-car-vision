# YOLO粗定位α卡尔曼滤波（2026-11-25，已部署）

用户要求：仅对粗定位角度α使用卡尔曼滤波，其余不变。

camera/angle_filter.py实现一维随机游走卡尔曼滤波。在CameraModule._capture的YOLO分支内，target_geometry得到原始α后更新滤波器；生成的CameraFrame.target_alpha、网页诊断/角度叠字及既有0x72 source=0串口姿态使用同一滤波结果。串口仍为十字节帧，角度仍为0.01度单位int16小端。

参数：过程噪声Q=3度平方/秒，观测噪声R=1度平方；预测P加Q乘真实帧间隔，K=P/(P+R)，更新α与协方差。首帧直接使用观测，初始P=R，不从零缓慢爬升。正常30fps时稳态增益约0.27；这是初始工程参数，未宣称已完成现场调参。滤波状态属于唯一相机采集线程，不增加线程、依赖或设备访问。

α属于[-90,90)度的180度周期连线方向，创新量取最短角差，防止89与-89被平均到0附近。无效/缺失α清空历史并保持不发送；帧间隔超过1秒、时间不递增时重新初始化。每次相机角色重开创建新滤波器，进入标靶精定位前清空历史，恢复YOLO后首个有效α直接初始化。

仅处理α。检测框、YOLO快照、三靶几何校验、原始框种子映射、dx/dy、物块/圆盘、相机参数、0x62指令和全部进入/退出门槛保持原样。精定位OpenCV计算的α及0x72 source=1完全不经此滤波。旧auto兼容入口的alignment_target仍独立根据原始检测框计算门控。

验证：test_angle_filter、test_target_pose、test_target_focus、test_command_modes、test_all_blocks共42项，41通过，1项板端原生库用例在Windows跳过。新测试覆盖独立卡尔曼公式、帧间隔、噪声抑制、阶跃跟随、180度跨界、缺失/重置及生产采集到发送的集成路径。测试过程未打开真实相机或UART。

用户随后明确要求部署：已完整备份，限定同步新增angle_filter.py、module.py及测试，板端214项回归全部通过且无跳过，ROS2重新构建、34个安装文件与源码一致。setuptools.find_packages自动包含新增Python模块；原生库未修改，保留现有ARM库并通过相关原生测试。原debug light_unable服务已恢复，enabled不变，图像与UART持续更新，NRestarts=0。现场平滑效果、延迟与MCU闭环待验证。

原module.py备份及实际命令、验证日志位于artifacts/coarse_alpha_kalman_20261125。
