# 恢复本车轮子回波：实际执行命令

2026-11-07，工作目录`D:\AIworkplace\RDKx5\26GongChuan_vision`。本轮用户确认板沿边平移、下沿接地，并要求仿真恢复本车轮子回波。以下记录实际命令，不列文件编辑工具操作；未操作RDK或实物串口。

8项本地几何/场景检查、语法检查和独立真实Gazebo/Cartographer轮子检查通过。按实测轮子阴影预期检查圆柱0/3点，不再将旧Disabled模式的双障碍可见性当作当前要求。已重载本项目原日常会话，保持原雷达位置，Auto实测选择Wheels；原始轮子匹配157点、SLAM输入对应0点，标靶0/0点。日常地图窗口保持运行，独立检查自有进程已退出。未知板位范围及实际外参仍为空。

## 1

```powershell
Get-Content -LiteralPath 'car26_new\docs\database.md' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\docs\architecture.md' -Encoding UTF8 -TotalCount 28; Get-Content -LiteralPath 'car26_new\docs\deployment.md' -Encoding UTF8 -TotalCount 62
```

## 2

```powershell
Get-Content -LiteralPath 'car26_new\simulation\create_car_world.py' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\start_lidar.ps1' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\start_lidar.sh' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\test_scan_visibility.py' -Encoding UTF8
```

## 3

```powershell
Get-Content -LiteralPath 'car26_new\simulation\field_constraints.json' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\docs\SLAM_FIELD_CONSTRAINTS.md' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\simple_car.py' -Encoding UTF8; rg -n 'car26_new|pure-algorithm|file-purpose' 'C:\Users\MonthWU\.codex\memories\MEMORY.md'
```

## 4

```powershell
Get-Content -LiteralPath 'car26_new\simulation\create_car_world.py' -Encoding UTF8 -Tail 100; Get-Content -LiteralPath 'car26_new\simulation\slam\test_gazebo.py' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\slam\verify_visibility.sh' -Encoding UTF8
```

## 5

```powershell
Get-Content -LiteralPath 'car26_new\simulation\start_lidar.ps1' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\start_lidar.sh' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\inspect_field_scan.py' -Encoding UTF8; wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,ppid,pgid,args
```

## 6

```powershell
python -X utf8 -m unittest discover -s car26_new/simulation -p test_scan_visibility.py -v; python -X utf8 -m unittest discover -s car26_new/simulation -p test_car_geometry.py -v; python -X utf8 -m unittest discover -s car26_new/simulation -p test_start_zones.py -v
```

## 7

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_wheels.sh
```

## 8

```powershell
wsl -d Gongchuang-Sim -u sim -- python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/wheel-returns/reload_daily.py
```

## 9

```powershell
$scanTokens = $null; $scanErrors = $null; [void][System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path 'car26_new\simulation\start_lidar.ps1'), [ref]$scanTokens, [ref]$scanErrors); if ($scanErrors.Count) { $scanErrors; exit 1 }; 'PowerShell syntax OK'; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_wheels.sh; python -X utf8 -m compileall -q car26_new/simulation/create_car_world.py car26_new/simulation/inspect_field_scan.py car26_new/simulation/slam/test_gazebo.py
```

## 10

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'source /opt/ros/jazzy/setup.bash && export ROS_DOMAIN_ID=83 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST && python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/inspect_field_scan.py --truth /home/sim/gongchuang_gazebo_ws/lidar_test.truth.json --output /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/wheel-returns/daily.json'
```

## 11

```powershell
@'
import json
from pathlib import Path
root = Path('car26_new')
rules = json.loads((root/'simulation/field_constraints.json').read_text(encoding='utf-8'))
assert rules['qr_board']['variation_axis'] == 'along_field_edge_in_ground_plane'
assert rules['qr_board']['current_simulation_bottom_z_m'] == 0
assert rules['qr_board']['allowed_region_m'] is None
assert rules['scan_observability']['wheels_include_own_vehicle'] is True
assert rules['lidar_mount']['extrinsic_calibrated'] is False
for name in ['docs/SLAM_FIELD_CONSTRAINTS.md', 'docs/architecture.md', 'docs/deployment.md', 'simulation/slam/README.md']:
    text = (root/name).read_text(encoding='utf-8')
    assert '等待本次澄清' not in text and '另待用户澄清' not in text
print('Latest clarification recorded; grounded board and unmeasured calibration preserved; UTF-8 entry documents OK.')
'@ | python -X utf8 -
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args | Select-String -Pattern 'start_lidar.sh|map_viewer.py|test_gazebo.py'
```
