@rem Purpose: launch the simplified car, SLAM and live map from the familiar Windows entrypoint.
@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_lidar.ps1" -CarModel -Slam %*
if errorlevel 1 pause
