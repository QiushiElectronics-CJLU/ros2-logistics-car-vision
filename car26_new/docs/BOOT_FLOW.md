# 开机比赛流程与录像策略

2026-11-26用户要求开机从start.sh开始，先扫二维码，再执行后续比赛流程；明确选择debug保留网页与诊断，并要求所有相机在work下禁止录像。

## 唯一开机入口

服务仍沿用car26-object.service，避免额外服务产生相机或串口竞争。名称中的object是历史名称，不代表现在跳过二维码。

```text
/etc/systemd/system/car26-object.service
  ExecStart=/root/Monthwu/GongChuang_vision_26/start.sh without-radar debug light_unable
    -> projects/without_radar/config/board.json
    -> mission.entry=qr
    -> 二维码相机及识别
    -> 识别结果按既有协议发送4次并flush
    -> 关闭二维码相机，再打开物块相机
    -> 物块识别、圆盘定位与标靶流程按既有下位机交互继续
```

这是当前无雷达比赛链路，不新增运动、雷达规划或MCU控制逻辑。二维码240fps配置、物块配置、模型与串口协议保持。补光参数light_unable只选择物块相机参数，不控制灯的供电。

既有下位机和网页任务切换指令仍会立即生效。下位机如果在扫码完成前发送`task_object`，程序将按协议提前切到物块，这不代表开机入口跳过扫码；本次没有增加忽略该指令的门控。

手动直接执行start.sh也默认without-radar；默认手动模式仍work、默认补光选项仍light_enable。显式object可单独启动物块识别，qr-test仍是无UART的独立二维码测试，两者均不作为完整比赛的开机入口。

## 录像规则

- work：公共相机采集代码禁止创建VideoWriter、录像目录或写视频帧，覆盖qr、object、prescan三个角色；即使recording.enabled=true也无效。
- debug：仍由recording.enabled控制是否录像，不因本次修改自动开启录像。当前默认配置为false。
- 独立二维码测试原本就禁用录像；圆盘测试无录像写入入口。网页预览不属于录像，仅debug提供。
- 原有历史录像不在此次任务中删除；离线图像输出、诊断日志不属于录像。

修改范围：start.sh、service/car26-object.service、src/car26_system/car26/camera/module.py及针对性回归。没有新增设备启动入口。

## 验证边界

回归通过人工帧运行真实采集循环，覆盖3个相机角色、work/debug及录像开关；检查work不创建目录、不创建VideoWriter，debug保持原开关行为。隔离Bash测试核对默认入口和显式object入口。

部署检查服务unit、ExecStart、enabled设置、实际配置和初始任务状态；不通过重启板卡或主动发送下位机比赛指令验证物理闭环。完整比赛实际表现仍以现场验收为准。证据与备份见artifacts/full_flow_boot_20261126。

2026-11-26部署核验：32项板端回归无跳过通过，ROS2构建、三个入口检查和systemd单元检查通过。19:09:54日志显示entry=qr，随后有81帧二维码采集；19:10:06收到UART的task_object后按既有规则切到物块。服务enabled保留，未执行板卡重启或主动发送任务指令。
