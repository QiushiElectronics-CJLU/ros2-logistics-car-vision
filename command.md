# 这个文档用于代替用户在codex中的对话  
这个对话时关于新项目的，不是旧的项目car_26，但是新项目是旧项目的继承提升

## 确定TODO

1. 一共将物块相机功能分为两部分：（识别物块，识别标靶），需要写好两部分分辨率切换的框架，可能最终是统一分辨率，但框架需要有
2. 下位机物块检测相机串口通信协议更改：
   1. 首先存在状态交流码`[Flagnum,BOOL]`用于统一上下机的任务进度，其中数据包采用帧头`[`，英文逗号作为分割`,`，`Flagnum`为一字节数据，由用户定义，`BOOL`为bool取值范围（0/1），其中`1`表示进入了对应状态，`0`表示退出了对应状态，注意此`BOOL`存在的意义是为了可能的状态嵌套情况，同时，状态交流码不能用于强制控制状态，只用于交流状态  
   2. 其次，与下位机的串口通信的数据包，帧头与帧尾改为`[`与`]`  

-----------

Flagnum对应表

| Flagnum（状态码） | 对应业务报文类型 | meaning |
| ------- | ----- | ----- |
| 0x60 | 0x70 | 二维码识别 |
| 0x61 | 0x71 | 物块识别 |
| 0x62 | 0x72 | 标靶识别 |

2026-11-22后续确认：BOOL在线上采用原始单字节00/01，状态通知只交流进度，不强制控制任务。正确二维码原文一定不含`]`，允许`[`作为正文；识别到二维码业务类型0x70后，读取至首个0x5D帧尾。

业务类别名称目录保存在`car26_new/assets/models/classes.name`，使用yellowblock、redblock、lightblueblock、greenblock、targetTwo、blackblock、darkblueblock、targetThree、targetOne。2026-11-22用户要求重写对应后，当前bin的输出索引改由`car26_new/assets/models/yolo11_x5.classes.json`按二进制SHA256绑定，不再将上述目录行号视为模型索引。当前绑定顺序为redblock、yellowblock、greenblock、blackblock、lightblueblock、darkblueblock、targetOne、targetTwo、targetThree；用户确认blue1为浅蓝、blue2为深蓝，串口语义码0x45/0x46保持。

物块按种类合在一包发送，num为当前有效种类数0～6，每种仅包含类别码及框中心相对画面中心的int16小端dx/dy，不发送框四角和宽高。完整新串口协议见`car26_new/docs/MCU_SERIAL_PROTOCOL.md`。
