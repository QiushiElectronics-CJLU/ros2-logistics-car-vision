# 扫描可见性修正：实际执行命令

日期：2026-11-07；工作目录`D:\AIworkplace\RDKx5\26GongChuan_vision`。保留成功与失败尝试，文件编辑工具操作不列入命令。未操作板端或实机串口。

已验证：独立真实Gazebo/Cartographer30秒检查通过；日常三个扫描阶段均为两个障碍6/3回波、两个标靶0/0；两障碍在地图中各3个占据格。用户确认关闭车体遮挡后采用SLAM测试默认值；已重载本项目旧日常会话并清除旧地图，保留新日常场景和自动地图窗口。

失败/诊断尝试说明：未设置SDF资源路径的展开命令报模型URI缺失，后续正式验证设置资源路径并返回Valid。第一轮仅移除标靶低矮外观仍有底边区域19点回波，检查明确失败；补充低于扫描面的地面/印刷几何可见性后通过。画布Ghostscript原生命令参数经Windows转发失败，后改用Pillow调用Ghostscript成功渲染。失败诊断命令保留供审阅，不建议直接照抄。

## 1

```powershell
Get-Content -LiteralPath 'car26_new\docs\architecture.md' -Encoding UTF8 -TotalCount 28; Get-Content -LiteralPath 'car26_new\docs\database.md' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\create_lidar_world.py' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\field_geometry.py' -Encoding UTF8
```

## 2

```powershell
rg -n 'target|obstacle|标靶|障碍|qr_board|turntable|visibility|collision' car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/models car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf -g '*.sdf' -g '*.config'; Get-Content -LiteralPath 'car26_new\simulation\evidence\slam-v1-gazebo\blue1.truth.json' -Encoding UTF8 -TotalCount 95
```

## 3

```powershell
Get-Content -LiteralPath 'car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\worlds\random_seeded.sdf' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\models\processing_station\model.sdf' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\models\cylinder_obstacle\model.sdf' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\models\raw_material_station\model.sdf' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\models\competition_field\model.sdf' -Encoding UTF8
```

## 4

```powershell
Get-Content -LiteralPath 'car26_new\simulation\test_car_geometry.py' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\slam\test_gazebo.py' -Encoding UTF8; rg -n '标靶|station|processing|高度|height|obstacle' car26_new/simulation/cad/README.md car26_new/simulation/README.md car26_new/simulation/gongchuang-gazebo-field-2027/README.md; wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args
```

## 5

```powershell
rg -n 'ring_|ring.*height|thickness|extrud|station_pad|processing_station' car26_new/simulation/gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/scripts -g '*.py'; Get-Content -LiteralPath 'car26_new\simulation\simple_car.py' -Encoding UTF8 -Tail 75; Get-Content -LiteralPath 'car26_new\simulation\cad\logistics_car\gazebo\model.json' -Encoding UTF8 -TotalCount 60
```

## 6

```powershell
Get-Content -LiteralPath 'car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\models\raw_material_station\model.sdf' -Encoding UTF8 -TotalCount 95; Get-Content -LiteralPath 'car26_new\simulation\slam\car26_slam\include\car26_slam\planar_core.hpp' -Encoding UTF8 -TotalCount 35
```

## 7

```powershell
wsl -d Gongchuang-Sim -u sim -- head -n 40 /home/sim/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/models/processing_station/model.sdf; wsl -d Gongchuang-Sim -u sim -- head -n 35 /home/sim/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/models/cylinder_obstacle/model.sdf; Get-Content -LiteralPath 'car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\scripts\scene_details.py' -Encoding UTF8 -TotalCount 52; Get-Content -LiteralPath 'car26_new\simulation\build.sh' -Encoding UTF8
```

## 8

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'source /opt/ros/jazzy/setup.bash && export ROS_DOMAIN_ID=83 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST && python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/inspect_field_scan.py --truth /home/sim/gongchuang_gazebo_ws/lidar_test.truth.json --output /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/scan-height/before.json'
```

## 9

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'source /opt/ros/jazzy/setup.bash && gz sdf -p /home/sim/gongchuang_gazebo_ws/lidar_test.sdf' | Select-String -Pattern '<vertical>|<min_angle>|<max_angle>' -Context 0,4
```

## 10

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'find /usr/share -path */lidar.sdf -o -path */ray.sdf'; Get-Content -LiteralPath 'car26_new\simulation\evidence\scan-height\before.json' -Encoding UTF8 -TotalCount 115
```

## 11

```powershell
Get-Content -LiteralPath 'car26_new\simulation\check_lidar.py' -Encoding UTF8 -TotalCount 100; rg -n 'self_ranges_m|self_ranges\(' car26_new/simulation -g '*.py' -g '*.json' -g '!*.truth.json' -g '!*.robot.json' -g '!model.json' -g '!before.json' -g '!map.json' -g '!scan.json' -g '!geometry.json' -g '!local_poses.json' -g '!COMMANDS*'
```

## 12

```powershell
python -X utf8 -m unittest discover -s car26_new/simulation -p test_start_zones.py -v; python -X utf8 -m unittest discover -s car26_new/simulation -p test_car_geometry.py -v
```

## 13

```powershell
Get-Content -LiteralPath 'car26_new\simulation\c1_scan_bridge.py' -Encoding UTF8 -TotalCount 70; Get-Content -LiteralPath 'car26_new\simulation\graphics.sh' -Encoding UTF8
```

## 14

```powershell
python -X utf8 -m unittest discover -s car26_new/simulation -p test_scan_visibility.py -v
```

## 15

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_visibility.sh
```

## 16

```powershell
python -X utf8 -m unittest discover -s car26_new/simulation -p test_scan_visibility.py -v; python -X utf8 -m unittest discover -s car26_new/simulation -p test_start_zones.py -v
```

## 17

```powershell
$parseTokens = $null; $parseErrors = $null; [void][System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path 'car26_new\simulation\start_lidar.ps1'), [ref]$parseTokens, [ref]$parseErrors); if ($parseErrors.Count) { $parseErrors | Format-List; exit 1 }; 'PowerShell syntax OK'; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_visibility.sh; python -X utf8 -m compileall -q car26_new/simulation/field_geometry.py car26_new/simulation/create_lidar_world.py car26_new/simulation/create_car_world.py car26_new/simulation/inspect_field_scan.py car26_new/simulation/slam/test_gazebo.py
```

## 18

```powershell
python -X utf8 -m unittest discover -s car26_new/simulation -p test_scan_visibility.py -v
```

## 19

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_visibility.sh
```

## 20

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -p 296,413,469,470 -o pid,ppid,pgid,sid,args
```

## 21

```powershell
wsl -d Gongchuang-Sim -u sim -- python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/scan-height/restart_daily.py
```

## 22

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'source /opt/ros/jazzy/setup.bash && export ROS_DOMAIN_ID=83 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST && python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/inspect_field_scan.py --truth /home/sim/gongchuang_gazebo_ws/lidar_test.truth.json --output /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/scan-height/daily-after.json --require-visibility'
```

## 23

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/start_map_viewer.sh --exit-after 6 --evidence /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/scan-height/live-view
```

## 24

```powershell
wsl -d Gongchuang-Sim -u sim -- gs -q -dSAFER -dBATCH -dNOPAUSE -dEPSCrop -sDEVICE=png16m -r110 -sOutputFile=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/scan-height/live-view/map.png /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/scan-height/live-view/canvas.ps
```

## 25

```powershell
wsl -d Gongchuang-Sim -u sim -- python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/scan-height/render_canvas.py
```

## 26

```powershell
python -X utf8 -m compileall -q car26_new/simulation/field_geometry.py car26_new/simulation/create_lidar_world.py car26_new/simulation/create_car_world.py car26_new/simulation/inspect_field_scan.py car26_new/simulation/slam/test_gazebo.py; wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args | Select-String -Pattern 'start_lidar.sh|map_viewer.py|test_gazebo.py|inspect_field_scan.py'; Get-Content -LiteralPath 'car26_new\simulation\evidence\scan-height\live-view\viewer.json' -Encoding UTF8
```
