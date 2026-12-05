# Purpose: launch the simplified car and /scan bridge by default; retain detailed CAD and fixed-lidar options.
# X/Y/YawDeg define sensor placement; Height applies to FixedLidar; HardwareRender selects experimental D3D12.
param([double]$X = 0.3, [double]$Y = 1.2, [double]$Height = 0.05,
      [double]$YawDeg = 0, [switch]$SoftwareRender, [switch]$HardwareRender,
      [switch]$CarModel = $true, [switch]$FixedLidar, [switch]$DetailedModel,
      [ValidateSet(1,2)][int]$StartZone = 1, [switch]$FixturePose, [switch]$Slam,
      [ValidateSet(0,1,2)][int]$StartClass = 0,
      [ValidateSet('Auto','Model','Wheels','Disabled')][string]$BodyOcclusion = 'Auto')
$ErrorActionPreference = 'Stop'
$linuxDirectory = '/mnt/' + $PSScriptRoot.Substring(0,1).ToLowerInvariant() + $PSScriptRoot.Substring(2).Replace('\','/')
if ($SoftwareRender -and $HardwareRender) { throw 'Choose one rendering mode' }
$render = if ($HardwareRender) { '0' } else { '1' }
if ($FixedLidar) { $CarModel = $false }
$car = if ($CarModel) { '1' } else { '0' }
$geometry = if ($DetailedModel) { 'cad' } else { 'simple' }
if ($FixedLidar -and $DetailedModel) { throw 'DetailedModel requires a car model' }
if ($DetailedModel -and -not $FixturePose) { throw 'Detailed CAD is unfolded; use -FixturePose for diagnostic preview' }
if ($CarModel -and -not $FixturePose -and ($PSBoundParameters.ContainsKey('X') -or $PSBoundParameters.ContainsKey('Y') -or $PSBoundParameters.ContainsKey('YawDeg'))) { throw 'Use -StartZone 1|2 for departure, or -FixturePose for diagnostic X/Y/YawDeg' }
if ($Slam -and -not $CarModel) { throw 'SLAM requires a car model' }
$zone = if ($FixturePose) { '0' } else { "$StartZone" }
$withSlam = if ($Slam) { '1' } else { '0' }
$occlusion = if ($BodyOcclusion -eq 'Auto') { if ($Slam -and -not $DetailedModel) { 'wheels' } else { 'model' } } else { $BodyOcclusion.ToLowerInvariant() }
if ($DetailedModel -and $occlusion -eq 'wheels') { throw 'Wheel-only lidar visibility requires the simplified car; choose Model for detailed CAD' }
if ($CarModel -and $PSBoundParameters.ContainsKey('Height')) { throw 'Car preview height comes from the CAD model; omit Height' }
$culture = [Globalization.CultureInfo]::InvariantCulture
wsl -d Gongchuang-Sim -u sim -- env "GC_SOFTWARE_RENDER=$render" "GC_CAR_MODEL=$car" "GC_CAR_GEOMETRY=$geometry" "GC_START_ZONE=$zone" "GC_WITH_SLAM=$withSlam" "GC_START_CLASS=$StartClass" "GC_BODY_OCCLUSION=$occlusion" bash "$linuxDirectory/start_lidar.sh" $X.ToString($culture) $Y.ToString($culture) $Height.ToString($culture) $YawDeg.ToString($culture)
if ($LASTEXITCODE -ne 0) { throw "Lidar simulation exited with code $LASTEXITCODE" }
