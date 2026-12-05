@echo off
rem Purpose: reopen the separate map window while the daily simulation keeps running.
wsl -d Gongchuang-Sim -u sim -- bash /mnt/d/AIworkplace/RDKx5/26GongChuan_vision/car26_new/simulation/slam/start_map_viewer.sh
