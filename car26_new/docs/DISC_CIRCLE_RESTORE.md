# 圆盘精定位恢复外缘拟合（2026-11-26，本地）

按用户要求，仅恢复圆盘定位算法，不使用git回退。复用11月25日改动物块倒三角算法前保留的DiscFinder、config/disc.json和native/disc_center.cpp：原图白色区域分割、RANSAC外缘椭圆拟合，返回中心、偏差及外缘质量数据。

无雷达projects/without_radar/config/board.json和独立物块config/board-object.json显式选择disc_centering.method=outer_edge。有雷达配置未改，缺省method仍为materials。材料推算代码保留。外缘配置启动检查重新校验parameter_file/native_library，在check_files时检查文件及17项阈值，不在未请求时加载库。

正式流程保留0x61确认、仅disc采集档位处理请求之后的当前帧、未检出继续搜索、无效偏差不回复、成功后仅一次既定9字节回复。同帧YOLO、卡尔曼、0x62、扫码流程、240fps二维码配置、work录像规则、相机曝光、采集尺寸和模型均不回退。每次拟合独立处理原图，不再等待两个物块的稳定窗口。

独立start.sh disc-test恢复相同外缘拟合，--config恢复为17项外缘阈值JSON，缺省config/disc.json；采集仍使用当前disc档位，保留debug预览限帧与有界运行，不加载YOLO、不打开UART。

修改前文件与哈希保存在artifacts/disc_circle_restore_20261126/before和before_hashes.json；最终差异见change_audit.json，命令见COMMANDS.md。没有整文件恢复正式流程或使用git reset/revert/checkout。

本次仅本地修改和无设备检查，没有SSH、部署、ARM/ROS2构建、服务启停或实机验收。板端后续需限定同步相关源码/配置与文档、检查原libcar26_disc.so和config/disc.json、重新构建ROS2并核对安装源码。C++未改；原生库存在且匹配时无需重建。采集分辨率保持当前640×360，偏差尺度保持当前原图像素。

外缘拟合给出投影椭圆中心；实际精度需实拍验证。Windows缺少原生库，本次原生图像测试跳过，不能据模拟测试声称已验证实机拟合效果。
