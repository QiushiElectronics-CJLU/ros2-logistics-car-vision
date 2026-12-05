# 图形故障修复实际执行命令（2026-11-03）

工作目录：`D:\AIworkplace\RDKx5\26GongChuan_vision`。包含只读诊断与两轮运行检查；编辑代码、读取网页与等待操作未列入。Linux图形与检查命令的完整内容在 `graphics.sh`、`verify.sh` 和 `check_lidar.py`。

## 1

```powershell
Get-Content -Raw -Encoding UTF8 'C:\Users\MonthWU\.codex\attachments\6817c022-1864-48cd-8fae-93c26bacbee8\已粘贴的文本.txt'
```

## 2

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/graphics.sh
Get-Content -Encoding UTF8 car26_new/simulation/start.ps1
Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.ps1
Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.sh
Get-Content -Encoding UTF8 car26_new/simulation/check_lidar.py
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,ppid,pgid,args
rg -n 'Gazebo|WSL|OpenGL' C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 3

```powershell
wsl -d Gongchuang-Sim -u sim -- env GC_EVIDENCE_DIR=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/graphics-fix bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh --gui --duration 30
```

## 4

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/evidence/graphics-fix/lidar/gui.log -Tail 8
Get-Content -Encoding UTF8 car26_new/simulation/evidence/graphics-fix/graphics.txt -TotalCount 10
```

## 5

```powershell
wsl -d Gongchuang-Sim -u sim -- env GC_EVIDENCE_DIR=/mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/graphics-fix-confirmed bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh --gui --duration 45
```

## 6

```powershell
Get-ChildItem car26_new/simulation/evidence/graphics-fix-confirmed/lidar -Recurse -File | Select-Object Name,Length | Format-Table -AutoSize
```

## 7

```powershell
$simCaptureResult = Get-Content -Raw -Encoding UTF8 car26_new/simulation/evidence/graphics-fix-confirmed/lidar/result.json | ConvertFrom-Json
wsl -d Gongchuang-Sim -u sim -- cp -- $simCaptureResult.screenshot /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/graphics-fix-confirmed/lidar/scene.png
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,ppid,pgid,args
python -m py_compile car26_new/simulation/check_lidar.py
$graphicsParseErrors = $null
[System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path car26_new/simulation/start.ps1),[ref]$null,[ref]$graphicsParseErrors) | Out-Null
$graphicsParseErrors
[System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path car26_new/simulation/start_lidar.ps1),[ref]$null,[ref]$graphicsParseErrors) | Out-Null
$graphicsParseErrors
```

