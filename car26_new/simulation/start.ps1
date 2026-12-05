# Purpose: open the built simulation in the dedicated WSL distribution.
# Layout selects a scene; SoftwareRender preserves compatibility; HardwareRender is opt-in.
param([string]$Layout = 'random_seeded', [switch]$SoftwareRender, [switch]$HardwareRender)
$ErrorActionPreference = 'Stop'
if ($Layout -notmatch '^[a-z0-9_]+$') { throw 'Invalid scene name' }
if ($SoftwareRender -and $HardwareRender) { throw 'Choose one rendering mode' }
$render = if ($HardwareRender) { '0' } else { '1' }
$driver = if ($HardwareRender) { 'd3d12' } else { 'llvmpipe' }
$linuxDirectory = '/mnt/' + $PSScriptRoot.Substring(0,1).ToLowerInvariant() + $PSScriptRoot.Substring(2).Replace([char]92,[char]47)
wsl -d Gongchuang-Sim -u sim -- env "GC_SOFTWARE_RENDER=$render" "GALLIUM_DRIVER=$driver" MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA bash "$linuxDirectory/start_field.sh" $Layout
if ($LASTEXITCODE -ne 0) { throw "Simulation exited with code $LASTEXITCODE" }
