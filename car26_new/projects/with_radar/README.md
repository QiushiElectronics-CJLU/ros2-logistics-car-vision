# 有雷达分项目

本项目使用实时雷达观测和UART7陀螺仪航向，识别圆形障碍物、归类地图编号并更新理论路线。共享camera、communication、HMI和模型，配置与统一启动入口独立于无雷达业务。

从父项目car26_new根目录运行（统一入口）：

```bash
./start.sh with-radar work
./start.sh with-radar debug --check
```

起点、道路、任务点和固定障碍全部通过config/route.json修改，格式与接口见[共享规划说明](../../docs/TODO1_NAVIGATION.md)。当前场地数据未填写，网页显示configuration_required；这不是已有实机路线。

雷达按现有接线配置UART1 /dev/ttyS1、460800；陀螺仪复用UART7 /dev/ttyS7、115200。接收[4]/[24]确认起点后直接按新扫描处理，不使用旧摄像头shot握手和三帧投票。雷达安装平移按用户要求忽略；航向由陀螺仪提供，x/y由雷达匹配。

用户已确认25格地图、4/24格中心近似起点及共同向左的初始航向，地图参数已填入obstacles.json。障碍物按原始字节`[0x59,num,id*]`合包，逗号在线上传输；7、8示例为`5B592C022C072C085D`。算法、参数及实机验证边界见[雷达调查说明](docs/RADAR_SURVEY.md)。本轮本地完成代码和模拟测试，未部署板端或改变现有无雷达开机服务。
