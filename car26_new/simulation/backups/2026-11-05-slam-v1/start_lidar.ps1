# Purpose: launch the simplified car and /scan bridge by default; retain detailed CAD and fixed-lidar options.
# X/Y/YawDeg define sensor placement; Height applies to FixedLidar; HardwareRender selects experimental D3D12.
param([double]$X = 0.3, [double]$Y = 1.2, [double]$Height = 0.05,
      [double]$YawDeg = 0, [switch]$SoftwareRender, [switch]$HardwareRender,
      [switch]$CarModel = $true, [switch]$FixedLidar, [switch]$DetailedModel)
$ErrorActionPreference = 'Stop'
$linuxDirectory = '/mnt/' + $PSScriptRoot.Substring(0,1).ToLowerInvariant() + $PSScriptRoot.Substring(2).Replace('\','/')
if ($SoftwareRender -and $HardwareRender) { throw 'Choose one rendering mode' }
$render = if ($HardwareRender) { '0' } else { '1' }
if ($FixedLidar) { $CarModel = $false }
$car = if ($CarModel) { '1' } else { '0' }
$geometry = if ($DetailedModel) { 'cad' } else { 'simple' }
if ($FixedLidar -and $DetailedModel) { throw 'DetailedModel requires a car model' }
if ($CarModel -and $PSBoundParameters.ContainsKey('Height')) { throw 'Car preview height comes from the CAD model; omit Height' }
$culture = [Globalization.CultureInfo]::InvariantCulture
wsl -d Gongchuang-Sim -u sim -- env "GC_SOFTWARE_RENDER=$render" "GC_CAR_MODEL=$car" "GC_CAR_GEOMETRY=$geometry" bash "$linuxDirectory/start_lidar.sh" $X.ToString($culture) $Y.ToString($culture) $Height.ToString($culture) $YawDeg.ToString($culture)
if ($LASTEXITCODE -ne 0) { throw "Lidar simulation exited with code $LASTEXITCODE" }
