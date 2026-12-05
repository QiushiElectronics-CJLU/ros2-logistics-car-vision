# 实车场地约束整理：实际执行命令

日期：2026-11-07。源项目范围：car26_new。本次仅记录用户规则、核对当前固定板位/平移外参限制；未改算法、仿真位姿或启停运行会话，未操作硬件或解除定位门控。上下波动方向与本车轮子回波处理另待用户澄清；机器可读要求文件中不填造范围或实测外参。

JSON格式与UTF-8文档检查通过，运行配置extrinsic_calibrated仍为false。未运行与文档变更无关的仿真测试。以下为实际命令，文件编辑工具操作不列入。

## 1

```powershell
rg -n 'car26_new|file-purpose|calibrat|SLAM' 'C:\Users\MonthWU\.codex\memories\MEMORY.md'; Get-Content -LiteralPath 'car26_new\docs\database.md' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\docs\architecture.md' -Encoding UTF8 -TotalCount 32; Get-Content -LiteralPath 'car26_new\docs\deployment.md' -Encoding UTF8 -TotalCount 19
```

## 2

```powershell
Get-Content -LiteralPath 'car26_new\config\system.json' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\cad\alignment.json' -Encoding UTF8; Get-Content -LiteralPath 'car26_new\simulation\motion_rules.json' -Encoding UTF8; rg -n 'anchor_geometry_confirmed|board_endpoints|board_candidates|extrinsic_calibrated|laser_extrinsic|confirmed_' car26_new/simulation/slam car26_new/src -g '*.py' -g '*.hpp' -g '*.cpp' -g '*.lua' -g '!test*'
```

## 3

```powershell
@'
import json
from pathlib import Path
root = Path('car26_new')
rules = json.loads((root/'simulation/field_constraints.json').read_text(encoding='utf-8'))
system = json.loads((root/'config/system.json').read_text(encoding='utf-8'))
assert rules['runtime_consumed'] is False
assert rules['lidar_mount']['extrinsic_calibrated'] is False
assert rules['qr_board']['allowed_region_m'] is None
assert system['radar']['extrinsic_calibrated'] is False
for name in ['docs/SLAM_FIELD_CONSTRAINTS.md', 'docs/architecture.md', 'simulation/slam/README.md']:
    (root/name).read_text(encoding='utf-8')
print('Requirements JSON and UTF-8 documents OK; unmeasured values remain null; hardware calibration remains false.')
'@ | python -X utf8 -
```
