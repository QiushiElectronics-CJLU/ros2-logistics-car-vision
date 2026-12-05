# SLAM场地网格显示修改：实际命令

日期：2026-11-07。所有命令从`D:\AIworkplace\RDKx5\26GongChuan_vision`执行；以下保留执行顺序和失败尝试，不列文件编辑工具操作。

结果：3项几何检查、1项双蓝区生成检查、两个蓝区人工消息/Tk边界检查通过；当前域83真实地图窗口读取12张地图/28个位姿后单独刷新显示。未重启Gazebo或定位核心，未连接RDK、串口或硬件。当前重开窗口属于独立窗口，按既有手动重开入口行为由用户关闭。

失败尝试：旧入口中的car26_new/AGENTS.md、command.md及父目录docs不存在，后续改读car26_new/docs；父目录不是Git仓库；rg Windows通配路径及一次WSL嵌套引号诊断失败。初轮Tk检查的X11截图失败，后改为画布导出，完整检查通过。保留下列命令用于审阅，失败诊断命令不建议照抄重跑。

## 1

```powershell
Get-Content -LiteralPath 'D:\AIworkplace\RDKx5\26GongChuan_vision\AGENTS.md' -Encoding UTF8; Get-Content -LiteralPath 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\AGENTS.md' -Encoding UTF8; rg -n 'workspace-memory|car26_new|gazebo|SLAM' 'C:\Users\MonthWU\.codex\memories\MEMORY.md'
```

## 2

```powershell
Get-Content -LiteralPath 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\command.md' -Encoding UTF8
```

## 3

```powershell
Get-Content -LiteralPath 'D:\AIworkplace\RDKx5\26GongChuan_vision\docs\architecture.md' -Encoding UTF8; Get-Content -LiteralPath 'D:\AIworkplace\RDKx5\26GongChuan_vision\docs\database.md' -Encoding UTF8; Get-Content -LiteralPath 'D:\AIworkplace\RDKx5\26GongChuan_vision\docs\deployment.md' -Encoding UTF8
```

## 4

```powershell
rg --files -g AGENTS.md -g '*viewer*' -g '*slam*' -g '*motion*' -g '*README*' -g '*test*' car26_new/simulation; git status --short
```

## 5

```powershell
$memoryLines = Get-Content -LiteralPath 'C:\Users\MonthWU\.codex\memories\MEMORY.md' -Encoding UTF8; $memoryLines[133..141]
```

## 6

```powershell
rg --files car26_new -g AGENTS.md -g command.md -g architecture.md -g database.md -g deployment.md -g '*HANDOFF*'; Get-ChildItem -LiteralPath 'car26_new' -Force | Select-Object Name,Mode
```

## 7

```powershell
Get-Content -LiteralPath 'car26_new\simulation\slam\map_viewer.py' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\slam\README.md' -Encoding UTF8
```

## 8

```powershell
Get-Content -LiteralPath 'car26_new\simulation\slam\run_slam.py' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\motion_rules.json' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\slam\start_map_viewer.sh' -Encoding UTF8
```

## 9

```powershell
Get-Content -LiteralPath 'car26_new\docs\architecture.md' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\docs\database.md' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\docs\deployment.md' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\start_lidar.ps1' -Encoding UTF8
```

## 10

```powershell
rg -n 'start.class|start.zone|viewer|robot.json|run_slam|local_pose|field_pose|field_initialized|anchor' car26_new/simulation/slam/car26_slam car26_new/simulation/start_lidar.ps1 car26_new/simulation/*.py; Get-Content -LiteralPath 'car26_new\simulation\run_car.sh' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\evidence\slam-map-view\viewer.json' -Encoding UTF8
```

## 11

```powershell
Get-Content -LiteralPath 'car26_new\simulation\start_lidar.sh' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\test_start_zones.py' -Encoding UTF8
```

## 12

```powershell
Get-Content -LiteralPath 'car26_new\simulation\create_car_world.py' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\slam\car26_slam\src\planar_frontend.cpp' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\slam\car26_slam\config\car26_2d.lua' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\打开SLAM地图.cmd' -Encoding UTF8
```

## 13

```powershell
Get-Content -LiteralPath 'car26_new\simulation\simple_car.py' -Encoding UTF8 -TotalCount 45; Get-Content -LiteralPath 'car26_new\simulation\VALIDATION.md' -Encoding UTF8 -Tail 65; wsl -l -q
```

## 14

```powershell
Get-Content -LiteralPath 'car26_new\simulation\slam\test_frontend.py' -Encoding UTF8 -TotalCount 55; Get-Content -LiteralPath 'car26_new\simulation\slam\verify_gazebo.sh' -Encoding UTF8 -TotalCount 65
```

## 15

```powershell
python -X utf8 -m unittest discover -s car26_new/simulation/slam -p test_map_view_geometry.py -v; python -X utf8 -m unittest discover -s car26_new/simulation -p test_start_zones.py -v
```

## 16

```powershell
Get-Content -LiteralPath 'C:\Users\MonthWU\.codex\skills\screenshot\SKILL.md' -Encoding UTF8
```

## 17

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'source /opt/ros/jazzy/setup.bash && export ROS_DOMAIN_ID=88 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST CAR26_VIEW_CHECK_OUTPUT=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/slam-field-grid && python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/check_map_viewer.py'
```

## 18

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'command -v gs; ps -u sim -o pid,args | rg "start_lidar|run_slam|map_viewer|gz sim"; ls -l /home/sim/gongchuang_gazebo_ws/lidar_test*.json'
```

## 19

```powershell
wsl -d Gongchuang-Sim -u sim -- which gs convert import pdftoppm; wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args
```

## 20

```powershell
Get-ChildItem -LiteralPath 'car26_new\simulation\evidence\slam-field-grid' -Recurse | Select-Object FullName,Length
```

## 21

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'source /opt/ros/jazzy/setup.bash && export ROS_DOMAIN_ID=88 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST CAR26_VIEW_CHECK_OUTPUT=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/slam-field-grid && python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/check_map_viewer.py'
```

## 22

```powershell
python -X utf8 -m compileall -q car26_new/simulation/slam/map_viewer.py car26_new/simulation/slam/map_view_geometry.py car26_new/simulation/slam/run_slam.py car26_new/simulation/slam/check_map_viewer.py car26_new/simulation/create_car_world.py; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/start_map_viewer.sh
```

## 23

```powershell
wsl -d Gongchuang-Sim -u sim -- python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/slam-field-grid/check_active_view.py --refresh-window
```

## 24

```powershell
Get-Content -LiteralPath 'car26_new\simulation\evidence\slam-field-grid\result.json' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\evidence\slam-field-grid\live\reopened-viewer.log' -Encoding UTF8; wsl -d Gongchuang-Sim -u sim -- ps -p 1015 -o pid,args
```

## 25

```powershell
python -X utf8 -m unittest discover -s car26_new/simulation/slam -p test_map_view_geometry.py -v; python -X utf8 -m unittest discover -s car26_new/simulation -p test_start_zones.py -v
```

## 26

```powershell
Get-Content -LiteralPath 'car26_new\simulation\VALIDATION.md' -Encoding UTF8 -TotalCount 24; Get-Process | Where-Object { $_.MainWindowTitle -like '*SLAM*' } | Select-Object Id,MainWindowTitle,MainWindowHandle
```

## 27

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -p 413,449,469,470,509,526,535,1015 -o pid,args
```
