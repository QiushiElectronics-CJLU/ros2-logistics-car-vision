# 车体轻量化实际命令（2026-11-04）

以下为本次实际执行的PowerShell命令，依执行顺序列出，含只读检查、备份、验证、启动与失败尝试。源码编辑与等待调用未列入。

失败说明：本地无car26_new/AGENTS.md，采用上级规则；旧geometry_summary路径不存在；通过标准输入传入WSL Bash时末尾CR导致一次--gui参数错误和一次末行true执行错误，随后改为直接运行脚本；第一次置前匹配遗漏窗口标题前的[WARN:COPY MODE]，改为包含匹配后找到窗口，窗口恢复返回True，置前返回False。这些失败不作为验证通过依据。

## 1

```powershell
rg -n "car26_new|RPLIDAR C1" C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 2

```powershell
Get-Content AGENTS.md -Encoding UTF8; Get-Content car26_new\AGENTS.md -Encoding UTF8; Get-Content car26_new\docs\architecture.md -Encoding UTF8; Get-Content car26_new\docs\database.md -Encoding UTF8; Get-Content car26_new\docs\deployment.md -Encoding UTF8
```

## 3

```powershell
Get-Content car26_new\simulation\create_car_world.py -Encoding UTF8; Get-Content car26_new\simulation\cad\prepare_car.py -Encoding UTF8; Get-Content car26_new\simulation\cad\logistics_car\gazebo\model.json -Encoding UTF8; Get-Content car26_new\simulation\verify.sh -Encoding UTF8; Get-Content car26_new\simulation\start_lidar.ps1 -Encoding UTF8; Get-Content car26_new\simulation\start_lidar.sh -Encoding UTF8
```

## 4

```powershell
Get-Content car26_new\simulation\check_lidar.py -Encoding UTF8; Get-Content car26_new\simulation\test_car_geometry.py -Encoding UTF8; Get-Content car26_new\simulation\cad\geometry_summary.json -Encoding UTF8; Get-Content car26_new\simulation\README.md -Encoding UTF8; wsl -d Gongchuang-Sim -u sim -- ps -eo pid,ppid,args
```

## 5

```powershell
@'
import json
from pathlib import Path
p=Path('car26_new/simulation/cad/logistics_car/assembly.json')
a=json.loads(p.read_text(encoding='utf-8'))
print(a.keys())
for c in a['components']:
 if any(s in c['name'] for s in ['小车底板','麦轮','雷达','夹爪','机械','立柱']): print(json.dumps(c,ensure_ascii=False))
'@ | & 'C:\Program Files\Python\python.exe' -
```

## 6

```powershell
@'
import json
from pathlib import Path
p=Path('car26_new/simulation/cad/logistics_car/assembly.json')
a=json.loads(p.read_text(encoding='utf-8'))
for c in a['components'][:15]: print(json.dumps(c,ensure_ascii=True))
'@ | & 'C:\Program Files\Python\python.exe' -
```

## 7

```powershell
@'
import json
from pathlib import Path
from itertools import product
import numpy as np
p=Path('car26_new/simulation/cad/logistics_car')
a=json.loads((p/'assembly.json').read_text(encoding='utf-8'))
m=json.loads((p/'gazebo/model.json').read_text())
o=np.array(m['cad_origin_m'])
for c in a['components']:
 if '/' not in c['name'] and c.get('box_m'):
  b=np.array(c['box_m']).reshape(2,3)
  v=(np.array(list(product(*zip(*b))))-o)[:,[2,0,1]]*[-1,-1,1]
  print(json.dumps({'name':c['name'],'bounds':np.round([v.min(0),v.max(0)],5).tolist(),'origin':np.round((np.array(c['transform'][9:12])-o)[[2,0,1]]*[-1,-1,1],5).tolist()},ensure_ascii=True))
'@ | & 'C:\Program Files\Python\python.exe' -
```

## 8

```powershell
$base='car26_new\simulation'; $backup=Join-Path $base 'backups\2026-11-04-simple-car'; New-Item -ItemType Directory -Force $backup | Out-Null; $files=@('create_car_world.py','start_lidar.ps1','start_lidar.sh','verify.sh','README.md','VALIDATION.md','cad\README.md'); foreach($file in $files){$dest=Join-Path $backup $file; New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null; Copy-Item -LiteralPath (Join-Path $base $file) -Destination $dest}; Copy-Item -LiteralPath car26_new\docs\architecture.md -Destination (Join-Path $backup 'architecture.md'); Copy-Item -LiteralPath car26_new\docs\deployment.md -Destination (Join-Path $backup 'deployment.md')
```

## 9

```powershell
$tokens=$null; $parseErrors=$null; [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path car26_new\simulation\start_lidar.ps1),[ref]$tokens,[ref]$parseErrors) | Out-Null; if($parseErrors){throw $parseErrors}; Push-Location car26_new\simulation; & 'C:\Program Files\Python\python.exe' -m unittest test_car_geometry test_c1_adapter -v; Pop-Location
```

## 10

```powershell
$script = @'
set -eo pipefail
here=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation
bash -n "$here/start_lidar.sh" "$here/verify.sh"
export GC_CAR_MODEL=1
export GC_EVIDENCE_DIR="$here/evidence/simple-car"
bash "$here/verify.sh" --gui
'@
$script | wsl -d Gongchuang-Sim -u sim -- bash
```

## 11

```powershell
wsl -d Gongchuang-Sim -u sim -- env GC_CAR_MODEL=1 GC_EVIDENCE_DIR=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/simple-car bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh --gui
```

## 12

```powershell
Get-Content car26_new\simulation\evidence\simple-car\lidar\result.json -Encoding UTF8; Get-Content car26_new\simulation\cad\README.md -Encoding UTF8; Get-Content car26_new\simulation\VALIDATION.md -Encoding UTF8
```

## 13

```powershell
wsl -d Gongchuang-Sim -u sim -- env GC_CAR_MODEL=1 GC_EVIDENCE_DIR=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/simple-car-final bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh --gui
```

## 14

```powershell
@'
import json
import xml.etree.ElementTree as ET
from pathlib import Path
p=Path('car26_new/simulation')
source=json.loads((p/'cad/logistics_car/gazebo/model.json').read_text())
truth=json.loads((p/'evidence/simple-car-final/check_world.truth.json').read_text())
car=truth['car_model']
assert car['sensor_position_body_m']==source['sensor_position_body_m']
assert car['sensor_yaw_deg']==source['sensor_yaw_deg']
model=ET.parse(p/'evidence/simple-car-final/check_world.sdf').getroot().find("world/model[@name='logistics_car']")
assert not model.findall('.//mesh')
assert len([v for v in model.findall('.//visual') if v.get('name').startswith('wheel_')])==4
assert len(model.findall('.//visual'))==16
print(json.dumps({'geometry':car['geometry'],'visual_count':16,'wheel_count':4,'car_mesh_count':0,'sensor_position_unchanged':True,'body_bounds_m':car['body_bounds_m']},indent=2))
'@ | & 'C:\Program Files\Python\python.exe' -
Push-Location car26_new\simulation
& 'C:\Program Files\Python\python.exe' -m unittest test_car_geometry test_c1_adapter -v
Pop-Location
wsl -d Gongchuang-Sim -u sim -- ps -eo pid,ppid,args
```

## 15

```powershell
$evidence=Join-Path (Resolve-Path car26_new\simulation) 'evidence\simple-car-live'; New-Item -ItemType Directory -Force $evidence | Out-Null; $launcher=Start-Process powershell.exe -WindowStyle Hidden -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',(Join-Path (Resolve-Path car26_new\simulation) 'start_lidar.ps1')) -RedirectStandardOutput (Join-Path $evidence 'launcher.log') -RedirectStandardError (Join-Path $evidence 'launcher-error.log') -PassThru; $launcher.Id
```

## 16

```powershell
$script = @'
set -eo pipefail
source /opt/ros/jazzy/setup.bash
export GZ_PARTITION=gongchuang_lidar_development
python3 - <<'PY'
import json
from pathlib import Path
import xml.etree.ElementTree as ET
p=Path('/home/sim/gongchuang_gazebo_ws/lidar_test.sdf')
a=json.loads(p.with_suffix('.truth.json').read_text())
model=ET.parse(p).getroot().find("world/model[@name='logistics_car']")
assert a['car_model']['geometry']=='simple_primitives'
assert not model.findall('.//mesh')
print('Interactive model:',a['car_model']['geometry'],'parts:',a['car_model']['primitive_count'])
PY
mkdir -p /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/simple-car-live/capture
gz service -s /gui/screenshot --reqtype gz.msgs.StringMsg --reptype gz.msgs.Boolean --timeout 10000 --req 'data: "/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/simple-car-live/capture"'
true
'@
$script | wsl -d Gongchuang-Sim -u sim -- bash
```

## 17

```powershell
$folder=Join-Path (Resolve-Path car26_new\simulation) 'evidence\simple-car-live'; $picture=Get-ChildItem -LiteralPath (Join-Path $folder 'capture') -Filter *.png | Sort-Object LastWriteTime -Descending | Select-Object -First 1; if(-not $picture){throw 'Gazebo screenshot missing'}; Copy-Item -LiteralPath $picture.FullName -Destination (Join-Path $folder 'scene.png'); Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class SimpleCarWindow {
 [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr hWnd,int command);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
}
'@
$window=Get-Process msrdc | Where-Object MainWindowTitle -Like 'Gazebo Sim*' | Select-Object -First 1; if(-not $window){throw 'Gazebo window missing'}; [SimpleCarWindow]::ShowWindowAsync($window.MainWindowHandle,9); [SimpleCarWindow]::SetForegroundWindow($window.MainWindowHandle); $window | Select-Object Id,MainWindowTitle; Get-Content (Join-Path $folder 'launcher-error.log') -Tail 12 -Encoding UTF8
```

## 18

```powershell
Get-Process | Where-Object MainWindowTitle | Select-Object Id,ProcessName,MainWindowTitle; Get-Content car26_new\simulation\evidence\simple-car-live\launcher.log -Tail 15 -Encoding UTF8; Get-Content car26_new\simulation\evidence\simple-car-live\launcher-error.log -Tail 15 -Encoding UTF8; wsl -d Gongchuang-Sim -u sim -- ps -eo pid,ppid,args
```

## 19

```powershell
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class SimpleCarFocus {
 [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr hWnd,int command);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
}
'@
$window=Get-Process msrdc | Where-Object MainWindowTitle -Like '*Gazebo Sim*' | Select-Object -First 1; if(-not $window){throw 'Gazebo window missing'}; [SimpleCarFocus]::ShowWindowAsync($window.MainWindowHandle,9); [SimpleCarFocus]::SetForegroundWindow($window.MainWindowHandle); $window | Select-Object Id,MainWindowTitle
```

