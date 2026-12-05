# C1仿真同步实际命令（2026-11-03）

以下按执行顺序记录本轮实际提交的命令。工作目录为 `D:\AIworkplace\RDKx5\26GongChuan_vision`。代码修改使用补丁工具，不列入命令；网页资料核对与图片查看也不属于shell命令。

包括只读调查与检查命令，不建议整份重新执行。30秒独立仿真检查两轮均返回0，4项方向与协议测试通过。18秒日常入口检查由timeout主动中断，经WSL返回1，随后已确认无测试进程残留。首次检查发现的ROS退出异常已修复，确认轮时序节点日志为空。

## 1

```powershell
rg -n "C1|雷达|RPLIDAR|460800|采样|扫描频|安装|外参" C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 2

```powershell
Get-Content -Encoding UTF8 car26_new/docs/architecture.md
Get-Content -Encoding UTF8 car26_new/docs/database.md
Get-Content -Encoding UTF8 car26_new/docs/deployment.md
rg --files car26_new -g '!simulation/.wsl/**' -g '!simulation/downloads/**' -g '!simulation/gongchuang-gazebo-field-2027/**' -g '*radar*' -g '*C1*' -g '*lidar*' -g '*.json' -g AGENTS.md
```

## 3

```powershell
Get-Content -Encoding UTF8 C:\Users\MonthWU\.codex\skills\rdk-x5-vision\SKILL.md
Get-Content -Encoding UTF8 car26_new/docs/RPLIDAR_C1_REFERENCE.md
Get-Content -Encoding UTF8 car26_new/config/system.json
Get-Content -Encoding UTF8 car26_new/src/car26_system/car26/radar/processing.py
Get-Content -Encoding UTF8 car26_new/src/car26_system/car26/radar/protocol.py
rg -n 'class Radar|radar|sample|scan_hz|range_|mount|extrinsic' car26_new/src/car26_system/car26/config.py car26_new/src/car26_system/car26/types.py
$lidarMemory = Get-Content -Encoding UTF8 C:\Users\MonthWU\.codex\memories\MEMORY.md
$lidarMemory[300..344]
```

## 4

```powershell
Get-Content -Encoding UTF8 car26_new/src/car26_system/car26/radar/module.py
Get-Content -Encoding UTF8 car26_new/src/car26_system/car26/types.py
Get-Content -Encoding UTF8 car26_new/simulation/create_lidar_world.py
Get-Content -Encoding UTF8 car26_new/simulation/check_lidar.py
Get-Content -Encoding UTF8 car26_new/simulation/verify.sh
Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.ps1
Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.sh
Get-ChildItem car26_new/config -File | Select-Object Name
$lidarMemory = Get-Content -Encoding UTF8 C:\Users\MonthWU\.codex\memories\MEMORY.md
$lidarMemory[300..344]
```

## 5

```powershell
Get-Content -Encoding UTF8 car26_new/src/car26_system/car26/__init__.py
Get-Content -Encoding UTF8 car26_new/simulation/README.md -TotalCount 100
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,ppid,pgid,args
```

## 6

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/create_lidar_world.py; Get-Content -Encoding UTF8 car26_new/simulation/check_lidar.py; Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.sh; Get-Content -Encoding UTF8 car26_new/simulation/verify.sh
```

## 7

```powershell
Get-Content -Encoding UTF8 car26_new/src/car26_system/car26/types.py; Get-Content -Encoding UTF8 car26_new/src/car26_system/car26/radar/processing.py; Get-Content -Encoding UTF8 car26_new/simulation/README.md; Get-Content -Encoding UTF8 car26_new/simulation/VALIDATION.md; Get-Content -Encoding UTF8 car26_new/docs/deployment.md; wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args
```

## 8

```powershell
wsl -d Gongchuang-Sim -u sim -- env PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation -p test_c1_adapter.py -v
```

## 9

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh
```

## 10

```powershell
wsl -d Gongchuang-Sim -u sim -- env GC_EVIDENCE_DIR=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/c1-sync PYTHONDONTWRITEBYTECODE=1 bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh --gui --duration 30
```

## 11

```powershell
wsl -d Gongchuang-Sim -u sim -- timeout --signal=INT --kill-after=10s 18s bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh
```

## 12

```powershell
rg -n '721|临时|尚未接入|仿真|C1' car26_new/docs/architecture.md; Get-Content -Encoding UTF8 car26_new/simulation/evidence/c1-sync/lidar/c1_timing.log; Get-Content -Encoding UTF8 car26_new/simulation/evidence/c1-sync/lidar_sdf_check.txt
```

## 13

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args; wsl -d Gongchuang-Sim -u sim -- env GC_EVIDENCE_DIR=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/c1-sync-confirmed PYTHONDONTWRITEBYTECODE=1 bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh --gui --duration 30
```

## 14

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args | Out-File -Encoding utf8 car26_new/simulation/evidence/c1-sync-confirmed/processes-after-check.txt; Get-Content -Encoding UTF8 car26_new/simulation/evidence/c1-sync-confirmed/processes-after-check.txt; Get-Item car26_new/simulation/evidence/c1-sync-confirmed/lidar/c1_timing.log | Select-Object Name,Length; Get-Content -Encoding UTF8 car26_new/simulation/evidence/c1-sync-confirmed/lidar/c1_timing.log
```

