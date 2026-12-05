# HWT101CT型号记录实际命令（2026-11-04）

本次只读取已有配置与文档、核对厂家网页，新增声明性JSON和说明；未运行或重启仿真，未操作RDK。JSON语法检查通过，未新增功能测试。

## 1

```powershell
rg -n "HWT101|gyro|陀螺仪" car26_new\simulation\README.md car26_new\simulation\simple_car.py car26_new\docs car26_new\config; rg -n "car26_new|gyro" C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 2

```powershell
Get-Content car26_new\simulation\create_car_world.py -Encoding UTF8; Get-Content car26_new\docs\database.md -Encoding UTF8
```

## 3

```powershell
& 'C:\Program Files\Python\python.exe' -m json.tool car26_new\simulation\gyro_profile.json
```

