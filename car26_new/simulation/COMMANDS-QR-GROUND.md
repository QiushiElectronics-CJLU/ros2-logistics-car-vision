# 二维码板接地修正实际命令（2026-11-07）

工作目录：D:\AIworkplace\RDKx5\26GongChuan_vision。按顺序记录只读检查、几何校验、语法、现有回归、有界Gazebo检查和实际启动；代码/文档编辑与等待未列入。初次检索中的Windows通配符路径和上游根目录路径不适用，已修正为嵌套的ROS包路径。没有操作实机、修改上游资产或改变雷达安装高度。

## 1

```powershell
Get-Content -Encoding UTF8 AGENTS.md; Get-Content -Encoding UTF8 car26_new/docs/architecture.md -TotalCount 35; Get-Content -Encoding UTF8 car26_new/docs/database.md -TotalCount 60; Get-Content -Encoding UTF8 car26_new/docs/deployment.md -TotalCount 50; rg -n 'car26_new' C:\Users\MonthWU\.codex\memories\MEMORY.md; rg -n 'qr|QR|二维码|0\.095|0\.297|0\.21' car26_new/simulation/create* car26_new/simulation/slam car26_new/simulation/motion_rules.json car26_new/simulation/gongchuang-gazebo-field-2027/models -g '*.py' -g '*.sdf' -g '*.json' -g '*.md' -g '*.cpp' -g '*.hpp'
```

## 2

```powershell
Get-ChildItem car26_new/simulation -Force | Select-Object Name,Mode; Get-Content -Encoding UTF8 car26_new/simulation/create_lidar_world.py; Get-Content -Encoding UTF8 car26_new/simulation/build.sh; Get-Content -Encoding UTF8 car26_new/simulation/start.ps1; Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.sh -TotalCount 45
```

## 3

```powershell
wsl -d Gongchuang-Sim -u sim -- ls /home/sim/gongchuang_gazebo_ws/src/gongchuang_gazebo_world
```

## 4

```powershell
rg -n -i 'qr|0\.297|0\.21' car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/models car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/worlds -g '*.sdf' -g '*.py'; Get-Content -Encoding UTF8 car26_new/simulation/test_start_zones.py; Get-Content -Encoding UTF8 car26_new/simulation/slam/verify_gazebo.sh; Get-Content -Encoding UTF8 car26_new/simulation/verify.sh -TotalCount 45
```

## 5

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -eo pid,pgid,args
```

## 6

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/models/qr_board/model.sdf; Get-Content -Encoding UTF8 car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf -TotalCount 70; Get-Content -Encoding UTF8 car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/scripts/start.sh -TotalCount 120; rg -n 'qr_board|0\.2' car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/src -g '*.py'
```

## 7

```powershell
python -m unittest discover -s car26_new/simulation -p "test_*.py"
```

## 8

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_gazebo.sh --gui
```

## 9

```powershell
rg -n '下沿|扫描面低于|高度不|不相交|0\.095|17\.6mm|17\.6 mm' car26_new/simulation/README.md car26_new/simulation/slam/README.md car26_new/docs/architecture.md; Get-Content -Encoding UTF8 car26_new/simulation/slam/test_gazebo.py -Tail 60
```

## 10

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/models/competition_field/model.sdf -TotalCount 60; Get-Content -Encoding UTF8 car26_new/simulation/evidence/slam-v1-gazebo/nodes/node-3.log -Tail 8; Get-Content -Encoding UTF8 car26_new/simulation/evidence/slam-v1-gazebo/gazebo.log -Tail 8
```

## 11

```powershell
python car26_new/simulation/field_geometry.py --world car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf --output car26_new/simulation/evidence/qr-grounded/field.sdf
```

## 12

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_field.sh
```

## 13

```powershell
$parseErrors=$null; [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path car26_new/simulation/start.ps1),[ref]$null,[ref]$parseErrors) | Out-Null; if($parseErrors){$parseErrors;exit 1}; python -m py_compile car26_new/simulation/field_geometry.py car26_new/simulation/create_lidar_world.py
```

## 14

```powershell
python car26_new/simulation/evidence/qr-grounded/check_geometry.py
```

## 15

```powershell
& '.\car26_new\simulation\start_lidar.ps1' -Slam -StartZone 1
```

结果：普通场地与整车覆盖场景的板外观和碰撞体下沿均为0m，上沿0.210m，中心0.105m，XY/yaw未变。源文件中心仍为0.200m，证明上游资产未修改。9项现有Python检查通过；实际Gazebo GUI有界检查通过。最后启动了修正后的蓝区1 SLAM会话供查看，地图窗口也随同开启。

