# 下位机定位数据方案讨论实际命令（2026-11-04）

本次只读核对现有通信编码和共享数据类型，并参考ROS坐标系及带不确定性的位姿消息规范。现有协议尚无实时定位帧，本次未修改串口编码、启动设备或发送数据；建议字段为待确认方案。

## 1

```powershell
rg -n "car26_new" C:\Users\MonthWU\.codex\memories\MEMORY.md; Get-Content car26_new\src\car26_system\car26\communication\protocol.py -Encoding UTF8; Get-Content car26_new\src\car26_system\car26\types.py -Encoding UTF8
```

