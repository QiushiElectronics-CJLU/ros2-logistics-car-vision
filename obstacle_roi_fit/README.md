# 障碍物 ROI 双组拟合结果

日期：2026-09-29。输入图像均为 1280×720。

本目录原有的 `source_annotations.json` 与 `merged/` 是用户重标前的存档，不能部署。用户随后重新提供六张照片的完整标注；当前项目权威数据、拟合脚本和运行文件位于 `../appli/framework/dnn/obstacle_roi/`。重标过程的临时文件保存在本目录的 `reannotation_20260929_pending.json` 与 `merged_20260929_reannotation/`。

## 方法

1. 将每个手工四边形规整为凸四边形，并统一为图像视觉逆时针顶点顺序。
2. 对同角度、同 label 的两组四边形，枚举循环起点和方向，选择角点均方根误差最小的配对。
3. 对已配对角点取逐点均值；仅有一个样本的框原样保留并标记低置信度。
4. 检查同角度 ROI 的凸多边形交叠；只对发生冲突的相邻 ROI，按两框中心连线的垂直平分线切分争议区，并保留 1 px 分隔。切分后若产生 5 顶点，删除面积贡献最小的冗余点，恢复为四边形。

## 输出

- `merged/0deg_runtime.json`、`45deg_runtime.json`、`90deg_runtime.json`：仅含 `n/label/pts/w`，可直接接现有消费者。
- `merged/all_angles_runtime.json`：三种角度合并文件。
- `merged/{angle}deg.json`：含样本数量、角点误差、中心漂移、置信度和重叠清理记录的审计版。
- `merged/{angle}deg_on_angle_pic*.jpg`：拟合框在两组原图上的叠加预览。
- `merged/fit_overview_3angles_2groups.jpg`：0°/45°/90°、组1/组2的六图总览。

## 已知限制

- 0° 的 label 4 只有组1单样本，置信度低。
- 0° 的 label 2 双组边界差异最大，融合后为中等置信度。
- 以下限制只描述本目录旧版 `merged/`：当时 label 13 未有有效 ROI。新版六图重标已在 45° 和 90° 补齐该区域，请以项目内的 `merged_runtime.json` 为准。
- 这些结果是共享像素模板；若实际运行时启停区/相机位姿变化大，应改为每组独立单应性或先做图像配准，不能把共享像素框当作世界坐标。
