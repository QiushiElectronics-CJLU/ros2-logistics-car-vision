# 本次实际执行命令

工作目录：`D:\AIworkplace\RDKx5\26GongChuan_vision`。按执行顺序记录，包含失败尝试和网络诊断；这不是需要全部重跑的安装清单。代码/文档编辑与等待操作未列入。

安装、构建、运行检查命令调用的脚本也保存在本目录，可直接检查脚本中的完整命令。

## 1

```powershell
Get-Location
Get-Command wsl,git -ErrorAction SilentlyContinue | Select-Object Name,Source
wsl --list --verbose
Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion
Get-Content -Encoding UTF8 D:\AIworkplace\AGENTS.md
Get-Content -Encoding UTF8 D:\AIworkplace\PROJECTS.md
```

## 2

```powershell
Get-Content -Encoding UTF8 D:\AIworkplace\RDKx5\AGENTS.md
Get-Content -Encoding UTF8 AGENTS.md
Get-Content -Encoding UTF8 PROJECT_HANDOFF.md
Get-ChildItem -Force car26_new | Select-Object Name,Mode
Get-PSDrive C,D | Select-Object Name,Free,Used
wsl --status
wsl -d Ubuntu-22.04 -- bash -lc 'cat /etc/os-release; id; ls /opt/ros 2>/dev/null; df -h /; ls -ld /mnt/wslg /dev/dxg 2>/dev/null'
```

## 3

```powershell
wsl --help
Get-PSDrive C,D | Format-Table Name,@{Name='FreeGB';Expression={[math]::Round($_.Free/1GB,1)}}
Get-ChildItem -Force car26_new\simulation -ErrorAction SilentlyContinue
Get-Content -Encoding UTF8 car26_new\.gitignore
```

## 4

```powershell
New-Item -ItemType Directory -Path car26_new\simulation -Force | Out-Null
git -c core.autocrlf=false clone https://github.com/cjh1230/gongchuang-gazebo-field-2027.git car26_new/simulation/gongchuang-gazebo-field-2027
```

## 5

```powershell
wsl --install Ubuntu-24.04 --name Gongchuang-Sim --location D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\.wsl\Gongchuang-Sim --no-launch --web-download
```

## 6

```powershell
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 7890,7897,10808,10809,1080,8080,20171 } | Select-Object LocalAddress,LocalPort,OwningProcess
Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' | Select-Object ProxyEnable,ProxyServer
Test-Path car26_new\simulation\gongchuang-gazebo-field-2027
```

## 7

```powershell
Get-Process wsl,wslservice -ErrorAction SilentlyContinue | Select-Object Name,Id,CPU
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalAddress -in '127.0.0.1','::1' } | Select-Object LocalAddress,LocalPort,OwningProcess
curl.exe -I --connect-timeout 8 --max-time 12 https://raw.githubusercontent.com/cjh1230/gongchuang-gazebo-field-2027/main/README.md
curl.exe -I --connect-timeout 8 --max-time 12 https://codeload.github.com/cjh1230/gongchuang-gazebo-field-2027/tar.gz/refs/heads/main
```

## 8

```powershell
curl.exe -I --connect-timeout 8 --max-time 12 https://github.com/cjh1230/gongchuang-gazebo-field-2027.git/info/refs?service=git-upload-pack
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalAddress -in '127.0.0.1','::1' } | Format-Table LocalAddress,LocalPort,OwningProcess -AutoSize
```

## 9

```powershell
Resolve-DnsName github.com -Type A | Select-Object Name,IPAddress
curl.exe -sS --connect-timeout 8 --max-time 15 'https://dns.google/resolve?name=github.com&type=A'
Get-CimInstance Win32_Process -Filter "Name='wsl.exe'" | Select-Object ProcessId,CommandLine
Get-ChildItem car26_new\simulation\.wsl -Force -ErrorAction SilentlyContinue
```

## 10

```powershell
curl.exe -I --resolve github.com:443:140.82.112.3 --connect-timeout 5 --max-time 8 'https://github.com/cjh1230/gongchuang-gazebo-field-2027.git/info/refs?service=git-upload-pack'
Get-CimInstance Win32_Process -Filter "Name='wsl.exe'" | Format-List ProcessId,CommandLine
```

## 11

```powershell
curl.exe -I --connect-timeout 8 --max-time 12 https://cloud-images.ubuntu.com/wsl/noble/current/ubuntu-noble-wsl-amd64-wsl.rootfs.tar.gz
curl.exe -I --connect-timeout 8 --max-time 12 https://api.github.com/repos/cjh1230/gongchuang-gazebo-field-2027/commits/main
```

## 12

```powershell
Resolve-DnsName api.github.com -Type A | Format-Table Name,IPAddress
curl.exe -I --connect-to github.com:443:api.github.com:443 --connect-timeout 5 --max-time 10 'https://github.com/cjh1230/gongchuang-gazebo-field-2027.git/info/refs?service=git-upload-pack'
curl.exe -sS --connect-timeout 8 --max-time 15 https://cloud-images.ubuntu.com/wsl/noble/
```

## 13

```powershell
Stop-Process -Id 36408,14716 -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path car26_new\simulation\downloads -Force | Out-Null
curl.exe -fL --retry 2 --connect-timeout 10 --max-time 600 https://releases.ubuntu.com/24.04.5/ubuntu-24.04.5-wsl-amd64.wsl -o car26_new/simulation/downloads/ubuntu-24.04.5-wsl-amd64.wsl
```

## 14

```powershell
curl.exe -fsSL --connect-timeout 8 --max-time 20 https://api.github.com/repos/cjh1230/gongchuang-gazebo-field-2027/commits/main -o car26_new/simulation/downloads/upstream-main.json
$upstreamCommit = Get-Content -Raw -Encoding UTF8 car26_new/simulation/downloads/upstream-main.json | ConvertFrom-Json
$upstreamCommit.sha
curl.exe -fL --connect-timeout 10 --max-time 120 "https://codeload.github.com/cjh1230/gongchuang-gazebo-field-2027/tar.gz/$($upstreamCommit.sha)" -o car26_new/simulation/downloads/field-source.tar.gz
```

## 15

```powershell
curl.exe -fsSL --retry 2 --connect-timeout 8 --max-time 120 https://codeload.github.com/cjh1230/gongchuang-gazebo-field-2027/tar.gz/refs/heads/main -o car26_new/simulation/downloads/field-source.tar.gz
if ($LASTEXITCODE -ne 0) { throw 'Source download failed' }
tar -tzf car26_new/simulation/downloads/field-source.tar.gz | Select-Object -First 12
curl.exe -sSI --connect-timeout 8 --max-time 12 https://cdimage.ubuntu.com/ubuntu-base/releases/24.04/release/ubuntu-base-24.04.3-base-amd64.tar.gz
curl.exe -sSI --connect-timeout 8 --max-time 12 https://mirrors.tuna.tsinghua.edu.cn/ubuntu-releases/24.04.5/ubuntu-24.04.5-wsl-amd64.wsl
```

## 16

```powershell
Get-Item car26_new\simulation\downloads\* | Format-Table Name,Length
Get-Process curl -ErrorAction SilentlyContinue | Format-Table Id,CPU,StartTime
```

## 17

```powershell
curl.exe -sSI --connect-timeout 6 --max-time 10 https://cdimage.ubuntu.com/ubuntu-base/releases/24.04/release/ubuntu-base-24.04.3-base-amd64.tar.gz
curl.exe -sSI --connect-timeout 6 --max-time 10 https://mirrors.tuna.tsinghua.edu.cn/ubuntu-releases/24.04.5/ubuntu-24.04.5-wsl-amd64.wsl
```

## 18

```powershell
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalAddress -in '127.0.0.1','::1','0.0.0.0' } | ForEach-Object { [pscustomobject]@{Port=$_.LocalPort;Process=(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName} } | Sort-Object Process,Port | Format-Table -AutoSize
Get-Content -Encoding UTF8 car26_new\docs\database.md
Get-Content -Encoding UTF8 car26_new\docs\deployment.md
```

## 19

```powershell
Get-CimInstance Win32_Process -Filter "ProcessId=29584" | Format-List ProcessId,CommandLine
Stop-Process -Id 29584 -ErrorAction SilentlyContinue
curl.exe -fL -C - --retry 2 --connect-timeout 10 --max-time 600 https://mirrors.tuna.tsinghua.edu.cn/ubuntu-releases/24.04.5/ubuntu-24.04.5-wsl-amd64.wsl -o car26_new/simulation/downloads/ubuntu-24.04.5-wsl-amd64.wsl
```

## 20

```powershell
New-Item -ItemType Directory -Path car26_new\simulation\downloads\source-preview -Force | Out-Null
tar -xzf car26_new/simulation/downloads/field-source.tar.gz -C car26_new/simulation/downloads/source-preview --strip-components=1
rg --files car26_new/simulation/downloads/source-preview -g AGENTS.md -g CMakeLists.txt -g package.xml -g '*.sh' -g '*launch*'
Get-Content -Encoding UTF8 car26_new/simulation/downloads/source-preview/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/CMakeLists.txt
Get-Content -Encoding UTF8 car26_new/simulation/downloads/source-preview/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/package.xml
Get-Content -Encoding UTF8 car26_new/simulation/downloads/source-preview/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/scripts/start.sh
curl.exe -fsSL --retry 2 --connect-timeout 10 --max-time 30 https://releases.ubuntu.com/24.04.5/SHA256SUMS -o car26_new/simulation/downloads/ubuntu-SHA256SUMS
```

## 21

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/downloads/source-preview/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/requirements-build.txt
Get-Content -Encoding UTF8 car26_new/simulation/downloads/source-preview/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/test/test_geometry.py -TotalCount 60
Get-Content -Encoding UTF8 car26_new/simulation/downloads/source-preview/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/scripts/runtime_check.py -TotalCount 100
Select-String -Path car26_new/simulation/downloads/ubuntu-SHA256SUMS -Pattern 'wsl-amd64'
```

## 22

```powershell
Get-Item car26_new\simulation\downloads\ubuntu-24.04.5-wsl-amd64.wsl | Format-List Length
curl.exe -sSI --connect-timeout 6 --max-time 10 https://mirrors.tuna.tsinghua.edu.cn/ros2/ubuntu/dists/noble/InRelease
curl.exe -sSI --connect-timeout 6 --max-time 10 https://mirrors.tuna.tsinghua.edu.cn/ubuntu/dists/noble/InRelease
```

## 23

```powershell
Get-Content -Encoding UTF8 car26_new\docs\architecture.md
Get-Content -Encoding UTF8 car26_new/simulation/downloads/source-preview/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf -TotalCount 90
Get-Content -Encoding UTF8 car26_new/simulation/downloads/source-preview/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/config/field_geometry.yaml -TotalCount 100
```

## 24

```powershell
Get-Item car26_new\simulation\downloads\ubuntu-24.04.5-wsl-amd64.wsl | Format-List Length
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 7890,7897,10808,10809,1080 } | Format-Table LocalAddress,LocalPort
```

## 25

```powershell
$simImage = 'D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\downloads\ubuntu-24.04.5-wsl-amd64.wsl'
$simHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $simImage).Hash.ToLowerInvariant()
if ($simHash -ne 'bb415d824822c4b878125729af451a5d18fb13d1cf5cbed9a7393ad64ac6039e') { throw 'Ubuntu image SHA256 mismatch' }
$simHash
wsl --import Gongchuang-Sim D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\.wsl\Gongchuang-Sim $simImage --version 2
```

## 26

```powershell
New-Item -ItemType Directory -Path car26_new\simulation\.wsl -Force | Out-Null
wsl --import Gongchuang-Sim D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\.wsl\Gongchuang-Sim D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation\downloads\ubuntu-24.04.5-wsl-amd64.wsl --version 2
```

## 27

```powershell
wsl -d Gongchuang-Sim -u root -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/setup_environment.sh
```

## 28

```powershell
python -c "import tarfile; t=tarfile.open('car26_new/simulation/downloads/field-source.tar.gz'); print(t.pax_headers)"
New-Item -ItemType Directory -Path car26_new\simulation\gongchuang-gazebo-field-2027 -Force | Out-Null
Copy-Item -Path car26_new\simulation\downloads\source-preview\* -Destination car26_new\simulation\gongchuang-gazebo-field-2027 -Recurse
curl.exe -sSI --connect-timeout 5 --max-time 8 'https://github.com./cjh1230/gongchuang-gazebo-field-2027.git/info/refs?service=git-upload-pack'
```

## 29

```powershell
curl.exe -sS -D - -H 'Host: github.com' --connect-timeout 5 --max-time 12 'https://github.com./cjh1230/gongchuang-gazebo-field-2027.git/info/refs?service=git-upload-pack' -o car26_new/simulation/downloads/git-service-check.bin
```

## 30

```powershell
$simRoot = [IO.Path]::GetFullPath('D:\AIworkplace\RDKx5\26GongChuan_vision\car26_new\simulation')
$simArchiveSource = [IO.Path]::GetFullPath((Join-Path $simRoot 'gongchuang-gazebo-field-2027'))
$simArchiveTarget = [IO.Path]::GetFullPath((Join-Path $simRoot 'downloads\archive-source'))
if (-not $simArchiveSource.StartsWith($simRoot + '\') -or -not $simArchiveTarget.StartsWith($simRoot + '\')) { throw 'Path outside simulation workspace' }
Move-Item -LiteralPath $simArchiveSource -Destination $simArchiveTarget
git -c core.autocrlf=false -c 'http.extraHeader=Host: github.com' clone https://github.com./cjh1230/gongchuang-gazebo-field-2027.git car26_new/simulation/gongchuang-gazebo-field-2027
```

## 31

```powershell
Get-ChildItem car26_new\simulation\gongchuang-gazebo-field-2027\.git\objects\pack -ErrorAction SilentlyContinue | Format-Table Name,Length
Get-CimInstance Win32_Process -Filter "Name='git-remote-https.exe'" | Format-List ProcessId,CommandLine
wsl -d Gongchuang-Sim -u root -- bash -lc 'cat /etc/os-release | head -n 3; ls -ld /mnt/wslg /dev/dxg; tail -n 3 /var/log/apt/history.log'
```

## 32

```powershell
Get-Content -Encoding ASCII car26_new/simulation/downloads/git-service-check.bin -TotalCount 8
Get-ChildItem car26_new\simulation\gongchuang-gazebo-field-2027\.git\objects\pack -ErrorAction SilentlyContinue | Format-Table Name,Length
```

## 33

```powershell
Stop-Process -Id 10676 -ErrorAction SilentlyContinue
```

## 34

```powershell
git -c core.autocrlf=false -c http.version=HTTP/1.1 -c http.lowSpeedLimit=1024 -c http.lowSpeedTime=30 -c 'http.extraHeader=Host: github.com' clone --depth 1 --single-branch --branch main https://github.com./cjh1230/gongchuang-gazebo-field-2027.git car26_new/simulation/gongchuang-gazebo-field-2027
```

## 35

```powershell
git -C car26_new/simulation/gongchuang-gazebo-field-2027 remote set-url origin https://github.com/cjh1230/gongchuang-gazebo-field-2027.git
git -C car26_new/simulation/gongchuang-gazebo-field-2027 config --local url.https://github.com./.insteadOf https://github.com/
git -C car26_new/simulation/gongchuang-gazebo-field-2027 config --local http.https://github.com./.extraHeader 'Host: github.com'
git -C car26_new/simulation/gongchuang-gazebo-field-2027 config --local http.version HTTP/1.1
git -C car26_new/simulation/gongchuang-gazebo-field-2027 rev-parse HEAD
git -C car26_new/simulation/gongchuang-gazebo-field-2027 status --short
wsl -d Gongchuang-Sim -u root -- bash -lc 'test -f /opt/ros/jazzy/setup.bash && echo ROS_INSTALLED; du -sh /var/cache/apt/archives; ps -C apt-get -o pid,etime,args'
```

## 36

```powershell
git -C car26_new/simulation/gongchuang-gazebo-field-2027 log -1 --format='%h %s'
wsl -d Gongchuang-Sim -u root -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/setup_environment.sh /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/build.sh /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh
python -m py_compile car26_new/simulation/create_lidar_world.py car26_new/simulation/check_lidar.py
```

## 37

```powershell
git -C car26_new/simulation/gongchuang-gazebo-field-2027 status --porcelain
$simParseErrors = $null
[System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path car26_new\simulation\start.ps1),[ref]$null,[ref]$simParseErrors) | Out-Null
$simParseErrors
[System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path car26_new\simulation\start_lidar.ps1),[ref]$null,[ref]$simParseErrors) | Out-Null
$simParseErrors
```

## 38

```powershell
wsl -d Gongchuang-Sim -u root -- bash -lc 'du -sh /var/cache/apt/archives; test -f /opt/ros/jazzy/setup.bash && echo ROS_READY; ps -C apt-get -o pid,etime,args'
```

## 39

```powershell
git -C car26_new/simulation/gongchuang-gazebo-field-2027 config --local core.autocrlf false
wsl -d Gongchuang-Sim -u root -- bash -lc 'du -sh /var/cache/apt/archives; test -f /opt/ros/jazzy/setup.bash && echo ROS_READY; ps -C apt-get -o pid,etime,args'
```

## 40

```powershell
wsl -d Gongchuang-Sim -u root -- bash -lc 'ps -C apt-get,dpkg -o pid,etime,args; test -f /opt/ros/jazzy/setup.bash && echo ROS_READY; id sim 2>/dev/null'
```

## 41

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/build.sh /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/gongchuang-gazebo-field-2027
```

## 42

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'glxinfo -B; source /opt/ros/jazzy/setup.bash; gz sim --versions; id'
git -C car26_new/simulation/gongchuang-gazebo-field-2027 status --short
```

## 43

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'ls /usr/lib/x86_64-linux-gnu/dri/; ls /usr/lib/wsl/lib/libd3d12*; printenv LIBGL_ALWAYS_SOFTWARE GALLIUM_DRIVER MESA_LOADER_DRIVER_OVERRIDE LD_LIBRARY_PATH; GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA glxinfo -B'
```

## 44

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh --gui
```

## 45

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/evidence/lidar_sdf_check.txt
Get-Content -Encoding UTF8 car26_new/simulation/evidence/graphics.txt -TotalCount 15
Get-ChildItem car26_new/simulation/evidence -Recurse | Select-Object FullName,Length | Format-Table -AutoSize
```

## 46

```powershell
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh --gui
```

## 47

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/evidence/lidar/gazebo.log -Tail 15
Get-Content -Encoding UTF8 car26_new/simulation/evidence/lidar/gui.log -Tail 10
Get-Content -Encoding UTF8 car26_new/simulation/evidence/lidar/bridge.log -Tail 10
```

## 48

```powershell
wsl -d Gongchuang-Sim -u sim -- bash -lc 'ps -u sim -o pid,ppid,pgid,args | grep -E "gz sim|gz-sim|parameter_bridge|check_lidar|start_lidar" | grep -v grep || true'
Get-Content -Encoding UTF8 car26_new/simulation/evidence/lidar/result.json
Get-Content -Encoding UTF8 car26_new/simulation/evidence/packages.txt
```

## 49

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,ppid,pgid,args
wsl -d Gongchuang-Sim -u sim -- timeout --signal=INT --kill-after=8s 12s bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh
```

## 50

```powershell
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,ppid,pgid,args
git -C car26_new/simulation/gongchuang-gazebo-field-2027 status --porcelain
```

## 51

```powershell
wsl -d Gongchuang-Sim -u sim -- cp /home/sim/gongchuang_gazebo_ws/log/latest_test/gongchuang_gazebo_world/stdout_stderr.log /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/colcon-tests.log
wsl -d Gongchuang-Sim -u sim -- cp /home/sim/gongchuang_gazebo_ws/log/latest_build/gongchuang_gazebo_world/stdout_stderr.log /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/evidence/build.log
wsl -d Gongchuang-Sim -u sim -- ps -u sim -o pid,ppid,pgid,args | Set-Content -Encoding UTF8 car26_new/simulation/evidence/processes-after-check.txt
wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/start_lidar.sh
wsl -d Gongchuang-Sim -u sim -- bash -n /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/verify.sh
python -m py_compile car26_new/simulation/create_lidar_world.py car26_new/simulation/check_lidar.py
```

## 52

```powershell
Get-Content -Encoding UTF8 car26_new/simulation/evidence/processes-after-check.txt
Get-Content -Encoding UTF8 car26_new/simulation/evidence/colcon-tests.log -Tail 8
Get-Content -Encoding UTF8 car26_new/simulation/start_lidar.ps1
Get-Content -Encoding UTF8 car26_new/simulation/启动雷达仿真.cmd
Get-ChildItem car26_new/simulation -File | Select-Object Name,Length | Format-Table -AutoSize
git -C car26_new/simulation/gongchuang-gazebo-field-2027 rev-parse --is-shallow-repository
git -C car26_new/simulation/gongchuang-gazebo-field-2027 status --short
```


