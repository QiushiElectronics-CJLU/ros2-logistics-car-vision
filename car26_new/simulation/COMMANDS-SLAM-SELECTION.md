# SLAM类别选型实际命令（2026-11-04）

本次只读核对传感器参考、蓝区规则、二维码板模型与名义场景，并补充README选型说明。未安装算法、运行SLAM或修改传感器安装位置。板面角宽为名义蓝区中心和无车体偏移假设下的几何估算，不是实测识别率。

## 1

```powershell
rg -n "qr_board|code_size|board|pose|size" car26_new\simulation\gongchuang-gazebo-field-2027\gongchuang_gazebo_ws\src\gongchuang_gazebo_world\models\qr_board\model.sdf; Get-Content car26_new\simulation\gyro_profile.json -Encoding UTF8; Get-Content car26_new\simulation\motion_rules.json -Encoding UTF8; rg -n "car26_new" C:\Users\MonthWU\.codex\memories\MEMORY.md
```

## 2

```powershell
@'
import json,math,xml.etree.ElementTree as ET
from pathlib import Path
p=Path('car26_new/simulation')
src=p/'gongchuang-gazebo-field-2027/gongchuang_gazebo_ws/src/gongchuang_gazebo_world'
w=ET.parse(src/'worlds/random_seeded.sdf').getroot().find('world')
b=next(x for x in w.findall('include') if x.findtext('uri')=='model://qr_board')
pose=list(map(float,b.findtext('pose').split()))
size=list(map(float,ET.parse(src/'models/qr_board/model.sdf').findtext('.//visual/geometry/box/size').split()))
a=json.loads((p/'cad/logistics_car/gazebo/model.json').read_text())
print('QR board pose:',pose,'size:',size)
print('Board vertical span:',pose[2]-size[2]/2,pose[2]+size[2]/2,'lidar scan height:',a['sensor_position_body_m'][2])
for x,y in [(2.25,2.25),(2.25,0.15)]:
 theta=[math.atan2(pose[1]+s*size[1]/2-y,pose[0]-x) for s in [-1,1]]
 span=abs(theta[1]-theta[0])*180/math.pi
 print('Nominal blue center:',x,y,'board apparent span deg:',span,'beam intervals at 0.72 deg:',span/0.72)
'@ | & 'C:\Program Files\Python\python.exe' -
```

