# 定位流程确认实际命令（2026-11-04）

本次读取现有规则并更新README设计顺序、启动假设、运行中地标选择和共同观测切换规则；没有启动仿真、实现定位节点或发送下位机指令。文档修改未新增测试。

## 1

```powershell
rg -n "car26_new" C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 2

```powershell
Get-Content car26_new\simulation\README.md -Encoding UTF8; Get-Content car26_new\simulation\motion_rules.json -Encoding UTF8
```

