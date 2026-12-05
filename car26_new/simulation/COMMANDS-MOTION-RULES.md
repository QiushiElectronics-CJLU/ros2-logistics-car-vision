# 蓝区运动规则核对实际命令（2026-11-04）

本次使用PDF阅读技能核对用户指定文件，提取10页文本，渲染并查看第3/4/9页。新增motion_rules.json为声明性要求，未改变当前静态入口，也未启动运动控制或操作RDK。JSON语法、源PDF哈希及两处蓝区与现有地图的坐标对应检查通过。

失败尝试：起初搜索了上游不存在的config/scripts简写目录，随后定位到真实包目录；2027*.pdf匹配到三个文件而非一个，断言停止，随后改为用户给出的精确文件路径。未使用错误文件的内容。

## 1

```powershell
Get-Content C:\Users\MonthWU\.codex\skills\pdf\SKILL.md -Encoding UTF8; rg -n "car26_new" C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 2

```powershell
Get-Content car26_new\simulation\README.md -Encoding UTF8; Get-Content car26_new\simulation\create_lidar_world.py -Encoding UTF8; Get-Content car26_new\docs\architecture.md -Encoding UTF8; Get-Item -LiteralPath 'D:\WeChat\xwechat_files\wxid_1wrjl782ozox12_902f\msg\file\2026-08\2027浙江省工创大赛-智能搬运赛道命题与运行.pdf' | Select-Object FullName,Length
```

## 3

```powershell
@'
import importlib.util
for name in ['pypdf','pdfplumber','fitz','pypdfium2']:
 print(name, bool(importlib.util.find_spec(name)))
'@ | & 'C:\Program Files\Python\python.exe' -
Get-Command pdftoppm,pdftotext -ErrorAction SilentlyContinue | Select-Object Name,Source
rg -n "blue|start|起始|起点|蓝|cell|grid" car26_new\simulation\gongchuang-gazebo-field-2027\README.md car26_new\simulation\gongchuang-gazebo-field-2027\config car26_new\simulation\gongchuang-gazebo-field-2027\scripts
```

## 4

```powershell
@'
from pathlib import Path
from pypdf import PdfReader
import hashlib
folder=Path('D:/WeChat/xwechat_files/wxid_1wrjl782ozox12_902f/msg/file/2026-08')
files=list(folder.glob('2027*.pdf'))
assert len(files)==1,files
p=files[0]
reader=PdfReader(str(p))
out=Path('car26_new/simulation/evidence/competition-rules')
out.mkdir(parents=True,exist_ok=True)
print('Pages:',len(reader.pages),'SHA256:',hashlib.sha256(p.read_bytes()).hexdigest())
for index,page in enumerate(reader.pages,1):
 text=page.extract_text() or ''
 (out/f'page-{index:02d}.txt').write_text(text,encoding='utf-8')
 print(f'PAGE {index}\n{text}')
'@ | & 'C:\Program Files\Python\python.exe' -
rg --files car26_new\simulation\gongchuang-gazebo-field-2027 -g '*yaml' -g '*json' -g '*md'
```

## 5

```powershell
@'
from pathlib import Path
from pypdf import PdfReader
import hashlib,sys
sys.stdout.reconfigure(encoding='utf-8')
p=Path(sys.argv[1])
reader=PdfReader(str(p))
out=Path('car26_new/simulation/evidence/competition-rules')
out.mkdir(parents=True,exist_ok=True)
print('Pages:',len(reader.pages),'SHA256:',hashlib.sha256(p.read_bytes()).hexdigest())
for index,page in enumerate(reader.pages,1):
 text=page.extract_text() or ''
 (out/f'page-{index:02d}.txt').write_text(text,encoding='utf-8')
 print(f'PAGE {index}\n{text}')
'@ | & 'C:\Program Files\Python\python.exe' - 'D:\WeChat\xwechat_files\wxid_1wrjl782ozox12_902f\msg\file\2026-08\2027浙江省工创大赛-智能搬运赛道命题与运行.pdf'
Get-Content car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\config\field_geometry.yaml -Encoding UTF8
Get-Content car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\config\mission.yaml -Encoding UTF8
```

## 6

```powershell
@'
from pathlib import Path
import fitz,sys
p=Path(sys.argv[1])
doc=fitz.open(p)
out=Path('car26_new/simulation/evidence/competition-rules')
for number in [3,4,9]:
 page=doc[number-1]
 page.get_pixmap(matrix=fitz.Matrix(1.7,1.7),alpha=False).save(out/f'page-{number:02d}.png')
print('Rendered PDF pages 3, 4, 9')
'@ | & 'C:\Program Files\Python\python.exe' - 'D:\WeChat\xwechat_files\wxid_1wrjl782ozox12_902f\msg\file\2026-08\2027浙江省工创大赛-智能搬运赛道命题与运行.pdf'
```

## 7

```powershell
@'
from pathlib import Path
import json,hashlib
import yaml
p=Path('car26_new/simulation')
rules=json.loads((p/'motion_rules.json').read_text(encoding='utf-8'))
source=Path(rules['source']['pdf_path'])
assert hashlib.sha256(source.read_bytes()).hexdigest()==rules['source']['sha256']
geometry=yaml.safe_load((p/'gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/config/field_geometry.yaml').read_text(encoding='utf-8'))
for zone,existing in zip(rules['blue_zones'],geometry['field']['starts']):
 assert zone['id']==existing['id']
 assert zone['lower_left_m']==existing['lower_left']
 assert zone['size_m']==geometry['field']['start_size']
 for start,size,center in zip(zone['lower_left_m'],zone['size_m'],zone['center_m']):
  assert abs(start+size/2-center)<1e-9
assert rules['mission']['return_zone_rule']=='same_as_selected_start_zone'
print('JSON valid; PDF SHA256 matched; both blue zones match existing field coordinates.')
'@ | & 'C:\Program Files\Python\python.exe' -
```

