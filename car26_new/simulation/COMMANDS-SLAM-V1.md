# SLAM第一版实际命令（2026-11-05）

以下按执行顺序记录实际发出的命令，含只读检查、安装、备份、构建、失败尝试、复验与日常启动。工作目录为 D:\AIworkplace\RDKx5\26GongChuan_vision。代码和文档编辑、等待工具不列入；没有连接RDK或物理串口。

注意：这份日志供检查和学习，不要整份重复执行。安装已完成；测试脚本会使用独立ROS域并清理自有进程组。末尾日常启动保留图形会话。

## 1

```powershell
Get-Location; Get-Content AGENTS.md -Encoding UTF8; Get-Content car26_new\docs\architecture.md -Encoding UTF8; Get-Content car26_new\docs\database.md -Encoding UTF8; Get-Content car26_new\docs\deployment.md -Encoding UTF8; rg -n "car26_new" C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 2

```powershell
Get-Content C:\Users\MonthWU\.codex\skills\rdk-x5-vision\SKILL.md -Encoding UTF8; Get-Content car26_new\command.md -Encoding UTF8; Get-Content car26_new\simulation\create_car_world.py -Encoding UTF8; Get-Content car26_new\simulation\simple_car.py -Encoding UTF8; Get-Content car26_new\simulation\start_lidar.ps1 -Encoding UTF8; Get-Content car26_new\simulation\start_lidar.sh -Encoding UTF8
```

## 3

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'command -v cmake; command -v g++; dpkg-query -W ros-jazzy-cartographer-ros ros-jazzy-slam-toolbox libeigen3-dev 2>/dev/null; apt-cache policy ros-jazzy-cartographer-ros; ps -eo pid,ppid,args'
```

## 4

```powershell
wsl -d Gongchuang-Sim -u root -- env DEBIAN_FRONTEND=noninteractive apt-get install -y ros-jazzy-cartographer-ros
```

## 5

```powershell
rg --files car26_new -g 'AGENTS.md' -g '*slam*' -g 'command.md' -g '*test*'; Get-Content car26_new\simulation\check_lidar.py -Encoding UTF8; Get-Content car26_new\simulation\c1_scan_bridge.py -Encoding UTF8; Get-Content car26_new\simulation\verify.sh -Encoding UTF8
```

## 6

```powershell
Get-Content command.md -Encoding UTF8; Get-Content car26_new\simulation\.gitignore -Encoding UTF8; Get-ChildItem car26_new -Force | Select-Object Name,Mode; Get-ChildItem car26_new\simulation -File | Select-Object Name; Get-Content car26_new\src\car26_system\car26\radar\processing.py -Encoding UTF8
```

## 7

```powershell
$backup='car26_new\simulation\backups\2026-11-05-slam-v1'; New-Item -ItemType Directory -Force $backup | Out-Null; $files=@('create_car_world.py','simple_car.py','start_lidar.ps1','start_lidar.sh','README.md','VALIDATION.md'); foreach($file in $files){Copy-Item -LiteralPath (Join-Path 'car26_new\simulation' $file) -Destination (Join-Path $backup $file)}; Copy-Item -LiteralPath car26_new\docs\architecture.md -Destination (Join-Path $backup 'architecture.md'); Copy-Item -LiteralPath car26_new\docs\deployment.md -Destination (Join-Path $backup 'deployment.md')
```

## 8

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.sh; Get-ChildItem car26_new/simulation/slam -ErrorAction SilentlyContinue
```

## 9

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/create_car_world.py; Get-Content -Encoding UTF8 car26_new/simulation/gyro_profile.json; Get-Content -Encoding UTF8 car26_new/simulation/test_car_geometry.py; Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.ps1; Get-Content -Encoding UTF8 car26_new/simulation/slam_localization_design.md -ErrorAction SilentlyContinue
```

## 10

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/build.sh
```

## 11

```powershell
python -m unittest discover -s car26_new/simulation -p "test_*.py"
```

## 12

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/create_lidar_world.py -TotalCount 200; Get-Content -Encoding UTF8 car26_new/simulation/check_lidar.py -TotalCount 115; Get-Content -Encoding UTF8 car26_new/docs/architecture.md -TotalCount 45; Get-Content -Encoding UTF8 car26_new/docs/deployment.md -TotalCount 45
```

## 13

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/build.sh
```

## 14

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_replay.sh
```

## 15

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/c1_scan_bridge.py; Get-Content -Encoding UTF8 car26_new/simulation/README.md -TotalCount 115; Get-Content -Encoding UTF8 car26_new/simulation/graphics.sh; Get-Content -Encoding UTF8 car26_new/simulation/VALIDATION.md -TotalCount 35; Get-Content -Encoding UTF8 car26_new/simulation/motion_rules.json
```

## 16

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_gazebo.sh --gui
```

## 17

```powershell
python -m unittest discover -s car26_new/simulation -p "test_*.py"
```

## 18

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/build.sh
```

## 19

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/evidence/slam-v1-gazebo/nodes/node-2.log -TotalCount 18; Get-Content -Encoding UTF8 car26_new/simulation/evidence/slam-v1-gazebo/nodes/node-6.log -TotalCount 8; git -C car26_new status --short
```

## 20

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/build.sh
```

## 21

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_frontend.sh
```

## 22

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_replay.sh
```

## 23

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/evidence/slam-v1-frontend/frontend.log; python car26_new/simulation/slam/render_evidence.py car26_new/simulation/evidence/slam-v1-replay/map.json
```

## 24

```powershell
@'
import ast, math, numpy as np
from pathlib import Path
p=Path('car26_new/simulation/slam/test_frontend.py')
tree=ast.parse(p.read_text(encoding='utf-8'))
f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='board_scan')
ns={'math':math,'np':np};exec(compile(ast.Module(body=[f],type_ignores=[]),str(p),'exec'),ns)
r=ns['board_scan']();points=np.array([[d*math.cos(-math.pi+i*2*math.pi/500),d*math.sin(-math.pi+i*2*math.pi/500)] for i,d in enumerate(r)])
clusters=np.split(points,np.where(np.linalg.norm(np.diff(points,axis=0),axis=1)>.06)[0]+1)
for c in clusters[1:-1]:
 if len(c)<5 or max(np.linalg.norm(c,axis=1))>1.6:continue
 dx,dy=c[-1]-c[0];span=math.hypot(dx,dy)
 print('candidate',len(c),'span',span,'length_error',.297-span)
 if abs(span-.297)>.04:continue
 for angle in [math.pi/2,-math.pi/2]:
  yaw=angle-math.atan2(dy,dx);mid=c.mean(axis=0);mid=(c[0]+c[-1])/2
  R=np.array([[math.cos(yaw),-math.sin(yaw)],[math.sin(yaw),math.cos(yaw)]])
  body=np.array([2.3985,1.2])-R@mid-R@np.array([.1058135619,-.0232093486])
  print('body',body,'yaw',yaw)
'@ | python -
```

## 25

```powershell
@'
import ast, math, numpy as np
from pathlib import Path
p=Path('car26_new/simulation/slam/test_frontend.py');tree=ast.parse(p.read_text(encoding='utf-8'));f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='board_scan')
for by in [2.12,2.13,2.14,2.15,2.16,2.18]:
 f.body[1].value=ast.parse('[2.12,'+str(by)+',math.pi]',mode='eval').body;ast.fix_missing_locations(f)
 ns={'math':math,'np':np};exec(compile(ast.Module(body=[f],type_ignores=[]),str(p),'exec'),ns);r=ns['board_scan']()
 points=np.array([[d*math.cos(-math.pi+i*2*math.pi/500),d*math.sin(-math.pi+i*2*math.pi/500)] for i,d in enumerate(r)])
 for c in np.split(points,np.where(np.linalg.norm(np.diff(points,axis=0),axis=1)>.06)[0]+1)[1:-1]:
  if len(c)>=5 and max(np.linalg.norm(c,axis=1))<1.6:print(by,len(c),np.linalg.norm(c[-1]-c[0]))
'@ | python -
```

## 26

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_frontend.sh
```

## 27

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_gazebo.sh --gui
```

## 28

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_frontend.sh
```

## 29

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/build.sh
```

## 30

```powershell
python -m unittest discover -s car26_new/simulation -p "test_*.py"
```

## 31

```powershell
python -m compileall -q car26_new/simulation/slam car26_new/simulation/create_car_world.py car26_new/simulation/simple_car.py car26_new/simulation/c1_scan_bridge.py
```

## 32

```powershell
$parseErrors = $null; [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path 'car26_new/simulation/start_lidar.ps1'), [ref]$null, [ref]$parseErrors) | Out-Null; if ($parseErrors) { $parseErrors; exit 1 }; $memoryLines = Get-Content -Encoding UTF8 'C:\Users\MonthWU\.codex\memories\MEMORY.md'; 102..105 | ForEach-Object { '{0}:{1}' -f ($_ + 1), $memoryLines[$_] }
```

## 33

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_frontend.sh
```

## 34

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh
```

## 35

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/build.sh
```

## 36

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_gazebo.sh
```

## 37

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_replay.sh
```

## 38

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/verify_frontend.sh
```

## 39

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -eo pid,pgid,args
```

## 40

```powershell
python car26_new/simulation/slam/render_evidence.py car26_new/simulation/evidence/slam-v1-gazebo/map.json
```

## 41

```powershell
& '.\car26_new\simulation\start_lidar.ps1' -Slam -StartZone 1
```

## 42

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'source /opt/ros/jazzy/setup.bash; export ROS_DOMAIN_ID=83 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST; timeout 8s ros2 topic echo /slam/status --once'
```

## 43

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'source /opt/ros/jazzy/setup.bash; export ROS_DOMAIN_ID=83 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST; timeout 8s ros2 topic echo /map --once --field info'
```

## 44

```powershell
$worldTruth = (wsl -d Gongchuang-Sim -u sim -- cat /home/sim/gongchuang_gazebo_ws/lidar_test.truth.json | Out-String | ConvertFrom-Json); [pscustomobject]@{BodyPose=$worldTruth.car_model.world_body_pose_m_rad;SensorPose=$worldTruth.sensor_pose_m_rad;Start=$worldTruth.car_model.departure_preset} | ConvertTo-Json -Depth 5
```

## 执行结果与保留项

- Cartographer ROS安装成功，car26_slam的Release构建及C++核心CTest通过。
- 9项Python回归、独立运动回放、Gazebo静态GUI检查及前端三数值门控检查通过，结果见VALIDATION.md。
- car26_new/command.md不存在，已改读父工作区command.md；car26_new不是Git仓库，git status尝试失败，未执行提交/覆盖。
- 首次板段边界测试因可见长度不足被拒绝，随后使用满足门限的独立测试夹具；未放宽生产门限。
- gyro_adapter最初在主动停测试时有ExternalShutdownException堆栈，已增加正常退出处理并复验。
- 使用Windows实际入口打开蓝区1 SLAM，读取/map及/slam/status确认运行；出生真值仅用于独立核对摆放。图形会话保留给用户。

