# 整车可见性修正：实际执行命令（2026-11-03）

工作目录：`D:\AIworkplace\RDKx5\26GongChuan_vision`。包含被用户中断前已完成的调查及后续修正验证。以下为实际提交的shell命令；补丁编辑与工具图片查看不列入。

一次调查中原有进程已关闭，因此/proc/280不存在；内联Python经Windows到WSL转义时丢失引号，随后改用标准输入传递脚本完成检查。默认Windows启动入口已验证，场景确含整车，截图成功，窗口置前成功。当前交互会话为用户保留打开。

## 1

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/启动雷达仿真.cmd; Get-Content -Encoding UTF8 car26_new/simulation/启动整车仿真.cmd; Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.ps1; Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.sh; Get-Item car26_new/simulation/cad/logistics_car/gazebo/body.stl,car26_new/simulation/cad/logistics_car/gazebo/model.json | Select-Object FullName,Length; wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args
```

## 2

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/create_car_world.py; rg -n 'car26_new|scope|命令' 'C:/Users/MonthWU/.codex/memories/MEMORY.md'
```

## 3

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,args; wsl -d Gongchuang-Sim -u sim -- cat /proc/280/environ | ForEach-Object { $_.Split([char]0) } | Where-Object { $_ -match '^GC_CAR_MODEL=' }; wsl -d Gongchuang-Sim -u sim -- python3 -c 'import xml.etree.ElementTree as E; p=E.parse("/home/sim/gongchuang_gazebo_ws/lidar_test.sdf"); print([m.get("name") for m in p.getroot().find("world").findall("model")])'
```

## 4

```powershell
$visibilityParseTokens = $null; $visibilityParseErrors = $null; [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path car26_new/simulation/start_lidar.ps1), [ref]$visibilityParseTokens, [ref]$visibilityParseErrors) > $null; if ($visibilityParseErrors.Count) { $visibilityParseErrors; exit 1 }; wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh; New-Item -ItemType Directory -Force car26_new/simulation/evidence/car-visible-now | Out-Null; $visibilityLaunch = Start-Process -FilePath powershell.exe -WindowStyle Hidden -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File','D:/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.ps1') -RedirectStandardOutput 'D:/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/car-visible-now/launcher.log' -RedirectStandardError 'D:/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/car-visible-now/launcher-error.log' -PassThru; $visibilityLaunch | Select-Object Id,ProcessName
```

## 5

```powershell
New-Item -ItemType Directory -Force car26_new/simulation/evidence/car-visible-now/capture | Out-Null
$visibilityCaptureScript = @'
set -eo pipefail
source /opt/ros/jazzy/setup.bash
export GZ_PARTITION=gongchuang_lidar_development
python3 - <<'PY'
import xml.etree.ElementTree as ET
world = ET.parse('/home/sim/gongchuang_gazebo_ws/lidar_test.sdf').getroot().find('world')
print('World models:', [item.get('name') for item in world.findall('model')])
PY
gz service -s /gui/screenshot --reqtype gz.msgs.StringMsg --reptype gz.msgs.Boolean --timeout 10000 --req 'data: "/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/car-visible-now/capture"'
'@
$visibilityCaptureScript | wsl -d Gongchuang-Sim -u sim -- bash
Get-Process | Where-Object { $_.MainWindowTitle -match 'Gazebo' } | Select-Object Id,ProcessName,MainWindowTitle,MainWindowHandle
Get-Content -Encoding UTF8 car26_new/simulation/evidence/car-visible-now/launcher-error.log -Tail 8
Get-ChildItem car26_new/simulation/evidence/car-visible-now/capture -Filter *.png | Select-Object Name,Length
```

## 6

```powershell
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class CarSimWindow {
    [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr hWnd, int command);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
}
'@
$carSimWindow = Get-Process msrdc -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like 'Gazebo Sim*' } | Select-Object -First 1
if ($carSimWindow) { [CarSimWindow]::ShowWindowAsync($carSimWindow.MainWindowHandle, 9) | Out-Null; [CarSimWindow]::SetForegroundWindow($carSimWindow.MainWindowHandle); $carSimWindow | Select-Object Id,MainWindowTitle }
$carSimCapture = Get-ChildItem car26_new/simulation/evidence/car-visible-now/capture -Filter *.png | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $carSimCapture) { throw 'Scene screenshot was not written' }
Copy-Item -LiteralPath $carSimCapture.FullName -Destination car26_new/simulation/evidence/car-visible-now/scene.png
Get-Item car26_new/simulation/evidence/car-visible-now/scene.png | Select-Object FullName,Length
```

