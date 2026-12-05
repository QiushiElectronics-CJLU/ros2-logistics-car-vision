# HWT101 / 100 Hz配置更正实际命令（2026-11-04）

本次读取用户指定README和产品快捷链接，将声明性型号改为HWT101、100 Hz单轴输出；115200取自README的已完成配置。JSON解析与配置一致性检查通过。未启动仿真或连接设备，未将通用解析器能力视为实际输出。语雀正文访问失败，未声称已核验该手册。

## 1

```powershell
Get-Content -LiteralPath 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/temp/RWTemp/2026-11/2c3855ea40846a2a4dc1ebfa7ad191f6/README.md' -Encoding UTF8; Get-Content -LiteralPath 'D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/temp/RWTemp/2026-11/2c3855ea40846a2a4dc1ebfa7ad191f6/产品资料.url' -Encoding UTF8; Get-Content car26_new\simulation\gyro_profile.json -Encoding UTF8; rg -n "car26_new" C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 2

```powershell
rg -n "HWT101CT|HWT101|频率.*待|实际.*频率" car26_new\simulation\README.md car26_new\simulation\VALIDATION.md car26_new\simulation\cad\README.md car26_new\docs\architecture.md
```

## 3

```powershell
@'
import json
from pathlib import Path
p=Path('car26_new/simulation/gyro_profile.json')
a=json.loads(p.read_text(encoding='utf-8'))
assert a['model']=='HWT101'
assert a['actual_device']['output_rate_hz']==100
assert a['actual_device']['baudrate']==115200
assert a['planned_simulation_contract']['nominal_period_s']==1/100
assert 'manufacturer_reference' not in a
print('Profile valid: HWT101, single Z axis, 100 Hz, 0.01 s, configured 115200; publisher not enabled.')
'@ | & 'C:\Program Files\Python\python.exe' -
```

