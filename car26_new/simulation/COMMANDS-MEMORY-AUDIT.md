# 数据记忆库归档核查实际命令（2026-11-07）

本次使用workspace-memory技能，只核查登记、检索和项目源文件，未登记工创项目、未导入或新增知识记录。search会按工具原有设计重建派生检索索引，不改变权威Markdown知识正文。

## 1

```powershell
rg -n -C 4 'workspace-memory|数据中心|sourceState|归档|导入' C:\Users\MonthWU\.codex\memories\MEMORY.md; Get-Content -Encoding UTF8 D:\AIworkplace\AGENTS.md -TotalCount 110; Get-Content -Encoding UTF8 D:\AIworkplace\PROJECTS.md -TotalCount 90; Get-ChildItem -LiteralPath D:\AIworkplace\数据中心 -Force | Select-Object Name,Mode
```

## 2

```powershell
Get-Content -Encoding UTF8 D:\AIworkplace\数据中心\AGENTS.md; Get-Content -Encoding UTF8 D:\AIworkplace\数据中心\workspace-memory\AGENTS.md; Get-Content -Encoding UTF8 D:\AIworkplace\数据中心\workspace-memory\skills\workspace-memory\SKILL.md; Get-Content -Encoding UTF8 D:\AIworkplace\数据中心\workspace-memory\README.md -TotalCount 150; Get-Content -Encoding UTF8 D:\AIworkplace\数据中心\workspace-memory\data\projects.json -ErrorAction SilentlyContinue
```

## 3

```powershell
node D:\AIworkplace\数据中心\workspace-memory\src\cli.ts projects
```

## 4

```powershell
node D:\AIworkplace\数据中心\workspace-memory\src\cli.ts search --all --query HWT101
```

## 5

```powershell
node D:\AIworkplace\数据中心\workspace-memory\src\cli.ts search --all --query 雷达
```

## 6

```powershell
node D:\AIworkplace\数据中心\workspace-memory\src\cli.ts search --all --query C1
```

## 7

```powershell
node D:\AIworkplace\数据中心\workspace-memory\src\cli.ts search --all --query SLAM
```

## 8

```powershell
Get-Item car26_new/simulation/gyro_profile.json,car26_new/simulation/c1_profile.py,car26_new/docs/RPLIDAR_C1_REFERENCE.md,car26_new/simulation/slam/README.md | Select-Object FullName,Length; Get-ChildItem -LiteralPath D:\AIworkplace\数据中心\workspace-memory\data\projects -Directory | Select-Object Name
```

核查结果：登记项目仅workspace-memory；HWT101、雷达、C1、SLAM的全库检索均为空。资料目前保存在工创car26_new项目自身的雷达参考文档、gyro_profile.json、c1_profile.py及SLAM说明中，尚未归档到集中数据记忆库。

