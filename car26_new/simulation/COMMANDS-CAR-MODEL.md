# 用户整车模型接入：实际执行命令（2026-11-03）

工作目录：`D:\AIworkplace\RDKx5\26GongChuan_vision`。以下按提交顺序逐条记录本轮shell命令，包括只读调查与失败尝试；代码编辑、网页查询、图片查看不属于shell命令。

不建议整份重新执行。早期CAD读取遇到自动接口转换、只读副本覆盖和无参数方法被映射为属性的问题，已在导入脚本中处理；完整原生STL用于装配几何。几何单元测试第一次因浮点精确相等断言失败，改为容差比较后，全部6项检查通过。部分调查命令最后的Get-Process在没有SolidWorks进程时返回1，此时含义为未找到该进程。主仿真验证返回0，30秒246帧，自体遮挡比较通过。

## 1

```powershell
Get-ChildItem -LiteralPath 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-11/物流小车/物流小车/' -Force | Select-Object Mode,Length,Name; rg --files 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-11/物流小车/物流小车/'
```

## 2

```powershell
rg -n 'C1|car26_new|simulation|仿真' 'C:/Users/MonthWU/.codex/memories/MEMORY.md'
```

## 3

```powershell
Get-Content -Encoding UTF8 car26_new/AGENTS.md; Get-Content -Encoding UTF8 car26_new/docs/architecture.md; Get-Content -Encoding UTF8 car26_new/docs/database.md; Get-Content -Encoding UTF8 car26_new/docs/deployment.md
```

## 4

```powershell
Get-Process SLDWORKS,FreeCAD,FreeCADCmd -ErrorAction SilentlyContinue | Select-Object Name,Id,Path; Get-ItemProperty 'Registry::HKEY_CLASSES_ROOT/SldWorks.Application/CLSID' -ErrorAction SilentlyContinue; Get-ChildItem -LiteralPath 'C:/Program Files/SOLIDWORKS Corp' -ErrorAction SilentlyContinue | Select-Object Name; Get-ChildItem -LiteralPath 'D:/SOLIDWORKS' -ErrorAction SilentlyContinue | Select-Object Name; Get-Command python,py,FreeCADCmd -ErrorAction SilentlyContinue | Select-Object Name,Source
```

## 5

```powershell
Get-Content -Encoding UTF8 AGENTS.md; Get-Content -Encoding UTF8 car26_new/simulation/create_lidar_world.py; Get-Content -Encoding UTF8 car26_new/simulation/check_lidar.py
```

## 6

```powershell
Get-ItemProperty 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application\CLSID' -ErrorAction SilentlyContinue; Get-Item 'D:/SOLIDWORKS/SOLIDWORKS/SLDWORKS.exe','C:/Program Files/SOLIDWORKS Corp/SOLIDWORKS/SLDWORKS.exe' -ErrorAction SilentlyContinue | Select-Object FullName,@{Name='Version';Expression={$_.VersionInfo.ProductVersion}}; Get-Command python,py -ErrorAction SilentlyContinue | Format-List Name,Source; python -c "import importlib.util; print({m: bool(importlib.util.find_spec(m)) for m in ['win32com','olefile','PIL','numpy','trimesh']})"
```

## 7

```powershell
rg --files 'D:/SOLIDWORKS/SOLIDWORKS' -g '*sldworks*' -g '*Interop*' -g '*api*' -g '*SLDWORKS*'; Get-Content -Encoding UTF8 'C:/Users/MonthWU/.codex/memories/MEMORY.md' | Select-Object -Skip 67 -First 8
```

## 8

```powershell
python car26_new/simulation/cad/inspect_solidworks.py --source 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-11/物流小车/物流小车' --output car26_new/simulation/cad/logistics_car
```

## 9

```powershell
python car26_new/simulation/cad/inspect_solidworks.py --source 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-11/物流小车/物流小车' --output car26_new/simulation/cad/logistics_car
```

## 10

```powershell
python car26_new/simulation/cad/inspect_solidworks.py --source 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-11/物流小车/物流小车' --output car26_new/simulation/cad/logistics_car
```

## 11

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/cad/logistics_car/assembly.json -TotalCount 20; Get-Process SLDWORKS -ErrorAction SilentlyContinue | Select-Object Id,Responding,MainWindowTitle; rg -n 'SolidWorks|SLDASM|CAD|COM' 'C:/Users/MonthWU/.codex/memories/MEMORY.md'
```

## 12

```powershell
python car26_new/simulation/cad/inspect_solidworks.py --source 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-11/物流小车/物流小车' --output car26_new/simulation/cad/logistics_car
```

## 13

```powershell
Get-ChildItem -LiteralPath car26_new/simulation/cad/logistics_car/meshes -File | Measure-Object -Property Length -Sum
```

## 14

```powershell
$modelReport = Get-Content -Raw -Encoding UTF8 car26_new/simulation/cad/logistics_car/assembly.json | ConvertFrom-Json; $modelReport | Select-Object status,open_errors,open_warnings,assembly_box_m,original_hashes_unchanged | ConvertTo-Json -Depth 5; $modelReport.components | Where-Object { $_.name -match '雷达|底板|麦轮|抓夹|摄像头|小车上板' } | ConvertTo-Json -Depth 5; $modelReport.components | Where-Object inspection_error | Group-Object inspection_error | Select-Object Count,Name; $modelReport.components | Where-Object { -not $_.mesh -and -not $_.suppressed -and -not $_.hidden } | Select-Object name,path,inspection_error | Format-Table -AutoSize
```

## 15

```powershell
$modelReport = Get-Content -Raw -Encoding UTF8 car26_new/simulation/cad/logistics_car/assembly.json | ConvertFrom-Json; $modelReport.components | Where-Object { $_.name -match '^(雷达|雷达固定板|小车底板|小车上板|左抓夹|右抓夹|摄像头、|40mm铜柱)' } | Select-Object name,@{Name='origin';Expression={($_.transform[9..11] -join ', ')}},@{Name='box';Expression={$_.box_m -join ', '}},@{Name='mesh_bounds';Expression={$_.mesh_bounds_m | ConvertTo-Json -Compress}},mesh | Format-List; $modelReport.components | Where-Object { -not $_.mesh -and -not $_.suppressed -and -not $_.hidden -and $_.name -notmatch '/' } | Select-Object name,path | Format-List
```

## 16

```powershell
python car26_new/simulation/cad/inspect_solidworks.py --source 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-11/物流小车/物流小车' --output car26_new/simulation/cad/logistics_car
```

## 17

```powershell
$modelReport = Get-Content -Raw -Encoding UTF8 car26_new/simulation/cad/logistics_car/assembly.json | ConvertFrom-Json; $modelReport.components | Group-Object suppressed,hidden | Select-Object Count,Name; $modelReport.components | Where-Object { $_.name -eq '雷达-1' } | Select-Object transform | ConvertTo-Json -Depth 5; python -c "import importlib.util; print(bool(importlib.util.find_spec('matplotlib')))"
```

## 18

```powershell
$modelReport = Get-Content -Raw -Encoding UTF8 car26_new/simulation/cad/logistics_car/assembly.json | ConvertFrom-Json; $modelReport.components | Where-Object { $_.name -match '^麦轮-1$|^ZDT_X42_L60Motor-1/ZDT_X42_L60Motor.STEP-1$' } | ConvertTo-Json -Depth 5; $modelReport.components | Where-Object inspection_error | Group-Object inspection_error | Select-Object Count,Name
```

## 19

```powershell
Add-Type -Path 'D:/SOLIDWORKS/SOLIDWORKS/SolidWorks.Interop.swconst.dll'; foreach ($cadEnumName in 'swUserPreferenceToggle_e','swUserPreferenceIntegerValue_e','swLengthUnit_e') { $cadEnumType = ('SolidWorks.Interop.swconst.' + $cadEnumName) -as [type]; [Enum]::GetNames($cadEnumType) | Where-Object { $_ -match 'STL|METER' } | ForEach-Object { '{0}.{1}={2}' -f $cadEnumName,$_ ,([int][Enum]::Parse($cadEnumType,$_)) } }
```

## 20

```powershell
python car26_new/simulation/cad/inspect_solidworks.py --source 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-11/物流小车/物流小车' --output car26_new/simulation/cad/logistics_car
```

## 21

```powershell
python car26_new/simulation/cad/preview_model.py
```

## 22

```powershell
python car26_new/simulation/cad/prepare_car.py; python car26_new/simulation/cad/preview_model.py
```

## 23

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.ps1; Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.sh; Get-Content -Encoding UTF8 car26_new/simulation/verify.sh; Get-Content -Encoding UTF8 car26_new/simulation/.gitignore; Get-Content -Encoding UTF8 car26_new/simulation/启动雷达仿真.cmd
```

## 24

```powershell
wsl -d Gongchuang-Sim -u sim -- env PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation -p test_car_geometry.py -v
```

## 25

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args; Get-Process SLDWORKS -ErrorAction SilentlyContinue | Select-Object Id,MainWindowTitle
```

## 26

```powershell
wsl -d Gongchuang-Sim -u sim -- env PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation -p test_*.py -v
```

## 27

```powershell
wsl -d Gongchuang-Sim -u sim -- env GC_CAR_MODEL=1 GC_EVIDENCE_DIR=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/car-model PYTHONDONTWRITEBYTECODE=1 bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh --gui --duration 30
```

## 28

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args | Out-File -Encoding utf8 car26_new/simulation/evidence/car-model/processes-after-check.txt; Get-Content -Encoding UTF8 car26_new/simulation/evidence/car-model/processes-after-check.txt; Get-Content -Encoding UTF8 car26_new/simulation/evidence/car-model/lidar_sdf_check.txt; Get-Item car26_new/simulation/evidence/car-model/lidar/c1_timing.log | Select-Object Name,Length; Get-Process SLDWORKS -ErrorAction SilentlyContinue | Select-Object Id,MainWindowTitle
```

## 29

```powershell
python car26_new/simulation/cad/prepare_car.py
```

## 30

```powershell
$cadParseTokens = $null; $cadParseErrors = $null; [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path car26_new/simulation/start_lidar.ps1), [ref]$cadParseTokens, [ref]$cadParseErrors) > $null; if ($cadParseErrors.Count) { $cadParseErrors; exit 1 }; 'PowerShell syntax OK'; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh
```

## 31

```powershell
wsl -d Gongchuang-Sim -u sim -- env PYTHONDONTWRITEBYTECODE=1 python3 /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/create_car_world.py --world /home/sim/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf --output /home/sim/gongchuang_gazebo_ws/lidar_test.sdf
```

