@rem Purpose: start the simplified car, SLAM and separate live map view.
@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_lidar.ps1" -CarModel -Slam %*
if errorlevel 1 pause
