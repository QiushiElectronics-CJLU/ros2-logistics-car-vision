# 实时地图视图实际命令（2026-11-05）

工作目录：D:\AIworkplace\RDKx5\26GongChuan_vision。以下包含只读检查、依赖安装、语法检查、实际启动、有界窗口验证和画布导出；代码编辑及等待未列入。启动命令保留了日常Gazebo与地图窗口，未连接实机。

## 1

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/slam/run_slam.py; Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.sh; Get-Content -Encoding UTF8 car26_new/docs/database.md -TotalCount 90; rg -n 'car26_new' C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 2

```powershell
Get-Content -Encoding UTF8 car26_new/docs/architecture.md -TotalCount 25; Get-Content -Encoding UTF8 car26_new/docs/deployment.md -TotalCount 42; Get-Content -Encoding UTF8 command.md -TotalCount 75
```

## 3

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'python3 -c "import tkinter; print(tkinter.TkVersion)"; dpkg-query -W python3-tk python3-pil fonts-noto-cjk 2>/dev/null; ps -eo pid,pgid,args'
```

## 4

```powershell
wsl -d Gongchuang-Sim -u sim -- dpkg-query -W python3-tk python3-pil fonts-noto-cjk
```

## 5

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -eo pid,pgid,args
```

## 6

```powershell
wsl -d Gongchuang-Sim -u root -- env DEBIAN_FRONTEND=noninteractive apt-get install -y python3-pil.imagetk fonts-wqy-microhei
```

## 7

```powershell
& '.\car26_new\simulation\start_lidar.ps1' -Slam -StartZone 1
```

## 8

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/start_map_viewer.sh --exit-after 8 --evidence /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/slam-map-view
```

## 9

```powershell
python -m py_compile car26_new/simulation/slam/map_viewer.py car26_new/simulation/slam/run_slam.py
```

## 10

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/evidence/slam-map-view/viewer.json; Get-ChildItem car26_new/simulation/evidence/slam-map-view | Select-Object Name,Length; wsl -d Gongchuang-Sim -u sim -- cat /home/sim/gongchuang_gazebo_ws/slam_runtime/map-viewer.log
```

## 11

```powershell
wsl -d Gongchuang-Sim -u sim -- which gs
```

## 12

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/启动雷达仿真.cmd; Get-Content -Encoding UTF8 car26_new/simulation/启动整车仿真.cmd; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh
```

## 13

```powershell
rg -n 'powershell.exe|双击.*启动SLAM|仍为轻量' car26_new/simulation/启动雷达仿真.cmd car26_new/simulation/启动整车仿真.cmd car26_new/simulation/README.md
```

## 14

```powershell
wsl -d Gongchuang-Sim -u root -- env DEBIAN_FRONTEND=noninteractive apt-get install -y ghostscript
```

## 15

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/start_map_viewer.sh --exit-after 5 --evidence /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/slam-map-view
```

## 16

```powershell
wsl -d Gongchuang-Sim -u sim -- gs -dSAFER -dBATCH -dNOPAUSE -dEPSCrop -sDEVICE=png16m -r100 -sOutputFile=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/slam-map-view/canvas.png /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/slam-map-view/canvas.ps
```

## 17

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/evidence/slam-map-view/viewer.json; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/start_map_viewer.sh; python -m py_compile car26_new/simulation/slam/map_viewer.py car26_new/simulation/slam/run_slam.py
```

## 18

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'source /opt/ros/jazzy/setup.bash; export ROS_DOMAIN_ID=83 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST; timeout 8s ros2 topic echo /map --once --field info'
```

## 19

```powershell
wsl -d Gongchuang-Sim -u sim -- gs -dSAFER -dBATCH -dNOPAUSE -dEPSCrop -sDEVICE=png16m -r100 '-sOutputFile=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/slam-map-view/canvas.png' /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/slam-map-view/canvas.ps
```

结果：5秒有界窗口收到9张地图与15个位姿；窗口退出后实时/map仍在更新。Tk/Pillow已安装，本次增加中文字体；Ghostscript仅用于检查原生画布导出的PS文件。首次嵌套引号检查与首次Ghostscript输出路径调用失败，随后分别改为直接调用及完整引用参数成功。WSLg不支持本次根窗口截屏方法，已去掉该方法，改用地图窗口自身导出的画布做检查。此列表供核查，不要整份重复执行。

