@echo off
rem Purpose: start the folded blue-zone-1 car, lidar and SLAM; no physical MCU connection.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_lidar.ps1" -CarModel -Slam %*
pause
