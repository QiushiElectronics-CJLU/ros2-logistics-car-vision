# OpenCV现场小功能速查

先理解程序关系可读[当前项目架构理解指南](PROJECT_ARCHITECTURE_GUIDE.md)；其中包含启动链、四模块、配置继承和算法文件定位。

配套代码：`examples/opencv_helpers.py`。21个单功能函数，可整体复制，也可只取需要的函数。仅依赖已安装的 `opencv-python` 或系统 OpenCV Python 绑定及 numpy；现场不运行pip安装。

代码不打开相机、不发UART、不改变正式程序。放在docs/examples中，不会被当前ROS包自动安装；接入业务需放到合适模块、补调用并按现场手册重启/构建。

## 约定

- OpenCV彩色图为 **BGR**；二值mask用uint8，0为背景、255为前景。
- `image.shape` 是 `(高,宽,通道)`；`cv2.resize` 参数是 `(宽,高)`；点是 `(x,y)`，切片是 `[y,x]`。
- 本工具偏差为 `dx=x-width/2`、`dy=y-height/2`，右/下为正。ROI内坐标需加偏移，缩放后需换算，才能回到原图坐标。
- 工具的角度/中心约定需与实际MCU协议核对；不要直接替换项目既有α符号、取整或分辨率尺度。
- 未检出用None或空列表，不能当成目标在(0,0)，也不要无条件发送上一帧结果。

## 函数清单

| 小功能 | 函数 | 返回 |
| --- | --- | --- |
| 等比例缩放 | `resize_keep(image, width)` | 新图；高度按比例计算 |
| ROI裁剪 | `crop_roi(image, (x,y,w,h))` | `(ROI副本,(x偏移,y偏移))` |
| 灰度 | `to_gray(image)` | 灰度图 |
| 高斯去噪 | `gaussian_blur(image, 5)` | 平滑图 |
| 固定/Otsu阈值 | `binary_mask(gray, threshold=None)` | mask；invert=True提取暗区域 |
| 局部阈值 | `adaptive_mask(gray, 31, 5)` | mask |
| HSV颜色分割 | `hsv_mask(bgr, ranges)` | 多区间并集mask |
| 开闭/腐蚀/膨胀 | `morph_mask(mask, operation, 3)` | 新mask |
| Canny边缘 | `canny_edges(gray, 50, 150)` | 边缘图 |
| 多区域提取 | `find_blobs(mask, min_area=100)` | 面积降序列表，元素含contour/area/center/bbox |
| 最大区域 | `largest_blob(mask, min_area=100)` | 区域字典或None |
| 旋转矩形 | `rotated_box(contour)` | 4×2浮点顶点 |
| 轮廓圆度 | `circle_score(contour)` | 浮点分数 |
| 霍夫圆 | `detect_circles(gray, ...)` | `(x,y,r)`列表 |
| 中心偏差 | `center_offset(point, image.shape)` | `(dx,dy)`浮点像素 |
| 两点倾角 | `line_angle(p1,p2)` | [-90,90)度 |
| 绘制区域 | `draw_blob(bgr, blob)` | 叠加后的副本 |
| 局部对比度增强 | `enhance_gray(gray)` | CLAHE灰度图 |
| 多边形近似 | `polygon_vertices(contour)` | 按轮廓顺序的N×2顶点 |
| 椭圆拟合 | `fit_ellipse(contour)` | 中心、两轴直径、OpenCV角度，或None |
| 直线段检测 | `detect_line_segments(edges)` | `(x1,y1,x2,y2)`列表 |

以下示例从 `docs/examples` 所在目录导入；也可将工具文件放到自己的脚本同目录。完整链路示例仅供复制，无需逐条运行全部。

## 1. 颜色物块：颜色 -> 去噪 -> 最大轮廓 -> 中心偏差

```python
import cv2
from opencv_helpers import hsv_mask, morph_mask, largest_blob, center_offset, draw_blob

image = cv2.imread("input.jpg")
if image is None:
    raise ValueError("图片读取失败")

# 红色跨越HSV色相首尾，要取两个区间；这里只是起始示例，现场按相机与光照调整。
red_ranges = [((0, 80, 60), (10, 255, 255)),
              ((170, 80, 60), (179, 255, 255))]
mask = hsv_mask(image, red_ranges)
mask = morph_mask(mask, "open", 3)   # 去小噪点
mask = morph_mask(mask, "close", 5)  # 补小缝
blob = largest_blob(mask, min_area=300)
if blob is not None:
    dx, dy = center_offset(blob["center"], image.shape)
    print("像素偏差", dx, dy)
else:
    print("本帧未检出")
cv2.imwrite("mask.png", mask)
cv2.imwrite("result.jpg", draw_blob(image, blob))
```

常用HSV初始区间（H:0～179；S/V:0～255），不是项目已标定参数：

| 颜色 | lower | upper |
| --- | --- | --- |
| 黄 | (20,80,60) | (35,255,255) |
| 绿 | (35,60,40) | (85,255,255) |
| 蓝 | (90,60,40) | (130,255,255) |
| 黑 | (0,0,0) | (179,255,50) |
| 白 | (0,0,180) | (179,50,255) |

颜色相近、阴影或反光时需重新取样，浅蓝/深蓝不宜只凭通用H阈值区分。曝光和增益会影响颜色与亮度。

## 2. 白色/暗色区域：灰度 -> 阈值 -> 轮廓

```python
from opencv_helpers import to_gray, gaussian_blur, binary_mask, find_blobs

gray = gaussian_blur(to_gray(image), 5)
mask = binary_mask(gray)                 # Otsu自动阈值，亮区域为前景
# mask = binary_mask(gray, 80, invert=True)  # 固定阈值提取暗区域
blobs = find_blobs(mask, min_area=300)
for blob in blobs:
    x, y, width, height = blob["bbox"]
    cx, cy = blob["center"]             # 轮廓面积质心，与外接框中心可能不同
```

Otsu适用于可分开的亮暗分布；照明不均可试adaptive_mask。形态学核过大可能合并相邻物块或抹掉细线。

## 3. ROI及缩放后的坐标还原

```python
from opencv_helpers import crop_roi, resize_keep

roi, (offset_x, offset_y) = crop_roi(image, (100, 50, 400, 300))
small = resize_keep(roi, 200)
# 假设算法在small中检测到(cx,cy)
cx, cy = 50.0, 40.0
original_x = cx * roi.shape[1] / small.shape[1] + offset_x
original_y = cy * roi.shape[0] / small.shape[0] + offset_y
```

这里用宽、高各自实际比例，避免整数缩放造成偏差；若采用YOLO letterbox补边，还必须先减补边再除缩放，不能直接套这个例子。

## 4. 圆与倾角

```python
from opencv_helpers import detect_circles, line_angle, circle_score

circles = detect_circles(gray, min_radius=10, max_radius=120,
                         min_distance=30, edge_threshold=100, vote_threshold=25)
for cx, cy, radius in circles:
    print(cx, cy, radius)

angle = line_angle((100, 80), (200, 90))
print("图像水平轴倾角", angle)
# 有轮廓时也可按circle_score(blob["contour"])做圆度筛选。
```

霍夫圆结果不自动排序或保证唯一；需按ROI、半径和几何关系筛选。透视下的圆常呈椭圆，现场圆盘外缘定位应优先保留项目已有拟合算法。当前三物块α要先按项目规则选点，不能随意选两个物块计算倾角。

## 5. 接入正式项目

图像算法放在 `car26/camera/` 对应模块，串口编码留在 `communication/`。先在已有授权图片上检查，再接入真实流程。Python/OpenCV适合现场小处理；帧率关键核心按项目要求使用C++。本示例没有加入每帧print或录像，可视化及终端输出仅用于debug。

## 6. 推测现场出题可能影响的处理方式

以下是依据本项目现有“扫码 → 物块 → 转盘/标靶定位”链路做的备赛推测，**不是已公布题目，也不代表这些替代算法已接入正式程序**。建议优先准备颜色/形状筛选、数量与排列、中心和角度规则；再准备光照、遮挡和分辨率适配。

当前物块与三类标靶先由YOLO检出；`camera/processing.py`负责面积和重叠过滤，`camera/material_angle.py`处理无雷达三物块单帧α；`native/target_focus.cpp`进行标靶圆定位，`native/disc_center.cpp`进行白色圆盘外缘拟合。先判定题目改变了哪一层，再选方法。

| 可能的题目/现场变化 | 可能影响的OpenCV处理 | 优先修改/准备位置 | 容易出错的地方 |
| --- | --- | --- | --- |
| 指定只识别某种颜色，或新增颜色 | YOLO框内HSV分割、颜色面积占比；必要时纯颜色轮廓定位 | 颜色规则放camera模块，调用`hsv_mask`/`find_blobs`；类别语义查`classmap.py`和模型映射 | HSV不能凭空给YOLO增加输出类别；黑影、反光不能直接当黑/白目标 |
| 方块换成圆、三角或矩形，按形状筛选 | 轮廓、`approxPolyDP`、凸性、长宽比、圆度 | `polygon_vertices`、`rotated_box`、`circle_score`；新增后处理规则 | 三个顶点不必然是真三角形，四个顶点不必然是正方形；透视会改变形状 |
| 目标数量从三个变两个/四个，要求计数或选一个 | 连通区域/轮廓计数、面积过滤、候选排序 | 简单二值图可`find_blobs`；已有YOLO结果优先改camera选择逻辑 | 粘连会少计数、阴影会多计数；当前0x71每类别只发一项，同色多目标涉及协议设计 |
| 目标排列改变，按最左、最右、最上或指定组合求角 | 点集筛选、排序、`atan2`、退化检查 | `camera/material_angle.py`；通用倾角可用`line_angle` | 当前规则为dy最大的点是下顶点；不能擅自换成绝对dy最大或任取两点 |
| 要求目标中心从框中心改成轮廓质心/圆心 | `moments`、椭圆/圆拟合 | 质心用`find_blobs`；几何圆心用`fit_ellipse`或既有原生算法 | 框中心、面积质心、投影椭圆中心和物理圆心不是同一概念 |
| 对齐参考点从图像中心改成偏置点 | ROI坐标还原、中心减参考点 | 原有相应偏差计算处；物块过滤参考与精定位参考分别查调用 | `center_offset`固定用图像中心；若题目给偏置点，需要明确改公式和MCU约定 |
| 标靶线条变粗/细、圆半径或距离变化 | 平滑核、Canny、半径范围、搜索ROI、轮廓支持率 | `target_focus`参数；必要时改`native/target_focus.cpp` | 核过大会抹掉细环；只降低霍夫门限会把孔洞/反光当圆 |
| 白色圆盘遮挡增多、出现小孔或背景白块 | 白色HSV分割、弧段提取、椭圆拟合、尺寸/支持率筛选 | `config/disc.json`、`native/disc_center.cpp` | 当前无雷达0x61用三物块α，改外缘参数不会改变该算法；部分弧拟合易出现离谱大椭圆 |
| 新增线条、边框或方向标记，要求测倾角 | Canny、HoughLinesP、方向聚类、选主边 | `detect_line_segments`配合`line_angle` | 最长线可能是场地边；必须先限制ROI/长度/位置，不能直接当作任务方向 |
| 光照变暗、局部阴影、反光变强 | 相机曝光/增益，灰度CLAHE、自适应阈值、颜色掩膜 | 先调当前生效的lighting profile；QR/几何支路可试`enhance_gray` | 高曝光可能拖影；CLAHE放大噪声，过曝丢失的纹理不能恢复；不要未经对照就增强YOLO输入 |
| 摄像头位置、图像分辨率或ROI改变 | 坐标偏移、尺度还原、面积/半径阈值缩放 | `recognition_modes`、`crop_roi`、本速查第3节 | 采集尺寸、YOLO处理尺寸和MCU像素尺度不同；线性缩放k时面积阈值约乘k²，不能都乘k |
| 镜头边缘形变、拍摄角度改变 | 内参去畸变；平面透视校正 | `camera/lens.py`及已有标定工具；俯视校正需另有明确需求 | 去畸变与透视变换不同；本地去畸变默认关闭且缺有效标定，不能填示例假参数启用 |
| 二维码变小、倾斜、背景复杂 | ROI、灰度/局部增强、放大后解码、必要时四角透视校正 | `camera/module.py`的`_decode_qr`；保留原图优先及pyzbar回退 | 放大不创造细节；阈值过强损伤码；内容格式改变主要改校验/解析，不一定改图像处理 |
| 识别抖动，题目要求稳定结果或更快响应 | 更小ROI、降采样、减少全图处理；如新规则允许可做时序筛选 | camera结果质量和耗时记录；帧率关键核心改C++ | 当前0x61是指令后一张有效帧，不加等待、不自动重试；不能直接加多帧平均改变规则 |

### 6.1 判断应该调参数还是改算法

1. **原图已经糊/过曝/目标太小**：先查采集与光照；后处理不能补回丢失细节。
2. **YOLO有框但目标被丢弃**：查置信度、面积、重叠与ROI规则；保存debug中间结果定位丢弃阶段。
3. **目标能检出但中心/角度不对**：查选点、几何公式、坐标变换和符号，不先换检测器。
4. **目标类别根本变化**：简单纯色/清晰几何可准备OpenCV候选方案；复杂纹理类别通常需要适配模型，不能只改类别名字。
5. **题目改变返回数量、单位或字段**：同时核对`communication/protocol.py`和MCU解析；OpenCV输出正确不等于协议正确。

### 6.2 对照现有函数选择最短处理链

| 题目关键词 | 建议起始链路 |
| --- | --- |
| 颜色、色块、指定颜色 | ROI → HSV → 开运算 → 轮廓 → 颜色/面积/位置筛选 |
| 三角、四边形、轮廓 | 灰度/HSV → 二值 → 轮廓 → 多边形近似 → 凸性/比例检查 |
| 圆环、圆盘、圆心 | ROI → 平滑/分割 → 密集边缘轮廓 → 椭圆/圆拟合 → 尺寸/残差检查 |
| 线、边框、倾角 | ROI → 灰度 → 去噪 → Canny → 霍夫线段 → 主边筛选 → 倾角 |
| 阴影、亮度不均 | 曝光确认 → 灰度CLAHE或局部阈值 → 比较原图结果 |
| 位置变化、偏移、距离变化 | 先还原坐标 → 统一参考系 → 按题目参考点求偏差 |

## 7. 推测题型的最小代码示例

以下输入仍为已读取的`image`，仅供离线图片验证。阈值均为调试起点，不是本项目已标定值。检测循环内无条件print、写图或显示窗口会影响帧率，接入时只在debug诊断中使用。

### 7.1 筛选三角形或凸四边形

```python
from opencv_helpers import to_gray, gaussian_blur, binary_mask, find_blobs, polygon_vertices

mask = binary_mask(gaussian_blur(to_gray(image), 5))
shape_candidates = []
for blob in find_blobs(mask, min_area=300):
    vertices = polygon_vertices(blob["contour"], epsilon_ratio=0.02)
    if len(vertices) in (3, 4) and cv2.isContourConvex(vertices.reshape(-1, 1, 2)):
        shape_candidates.append((len(vertices), blob))
```

背景较亮时可换`invert=True`，颜色物体可改用HSV掩膜。若要“正方形”，还需验证边长、角度及透视条件，不能只判断四个顶点。

### 7.2 圆在图中呈椭圆时，保留密集轮廓点

```python
from opencv_helpers import to_gray, gaussian_blur, canny_edges, fit_ellipse

edges = canny_edges(gaussian_blur(to_gray(image), 5), 50, 150)
# fitEllipse至少需要5点，矩形/简化轮廓可能不足；这里用CHAIN_APPROX_NONE。
contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
ellipse_candidates = []
for contour in contours:
    ellipse = fit_ellipse(contour)
    if ellipse is None:
        continue
    (cx, cy), (diameter1, diameter2), angle = ellipse
    minor, major = sorted((diameter1, diameter2))
    if 20 <= minor <= major <= 240 and minor / major >= 0.65:
        ellipse_candidates.append(ellipse)
```

这里只得到几何候选，没有验证弧覆盖、拟合残差、目标身份和遮挡。本项目已有圆盘/标靶原生算法包含更严格筛选，现场优先调整其参数。强透视下，图像椭圆中心一般不能直接当作物理圆心的透视投影。

### 7.3 新增直线方向测量

```python
from opencv_helpers import crop_roi, to_gray, gaussian_blur, canny_edges, detect_line_segments, line_angle

# 示例ROI；按实际图像修改，矩形必须完全位于图内。
roi, offset = crop_roi(image, (100, 50, 200, 100))
edges = canny_edges(gaussian_blur(to_gray(roi), 3))
segments = detect_line_segments(edges, threshold=25, min_length=60, max_gap=8)
# 假定题目明确要近水平线，先按方向筛选；没有合适线时保持None。
candidates = [s for s in segments if abs(line_angle(s[:2], s[2:])) < 30]
selected_angle = None
if candidates:
    x1, y1, x2, y2 = max(candidates, key=lambda s: (s[2]-s[0])**2 + (s[3]-s[1])**2)
    selected_angle = line_angle((x1, y1), (x2, y2))
```

平移ROI不改变角度；若横纵缩放比例不同，角度会变。实际有多条边时还需按题目规则定位目标，不能只保留最长边。

### 7.4 扫码/灰度支路的光照补偿备选

```python
from opencv_helpers import to_gray, enhance_gray

detector = cv2.QRCodeDetector()   # 正式循环中复用实例
text, points, _ = detector.detectAndDecode(image)  # 原图优先
if not text:
    corrected = enhance_gray(to_gray(image), clip_limit=2.0, grid_size=(8, 8))
    text, points, _ = detector.detectAndDecode(corrected)
# 若仍为空，本帧没有有效结果；继续项目已有备用解码流程，不伪造内容。
```

局部增强仅作失败后的备选，比较耗时与真实解码率后再接入；保留项目原有UTF-8、终止符校验和发送流程。二维码内容语法变化要单独修改解析，不能用增强图像代替内容校验。

## 8. 这些变化如何生效

修改外部JSON阈值：检查后重启应用，通常不用编译。修改Python筛选/几何：重启加载，按交付要求运行`bash scripts/build.sh`更新ROS安装副本。修改`native/target_focus.cpp`或`native/disc_center.cpp`：先分别运行`bash scripts/build_focus.sh`或`bash scripts/build_disc.sh`，然后按项目交付流程重启。完整命令见[断网现场手册](FIELD_OFFLINE_GUIDE.md)。

本节只扩充速查和独立工具，没有接入正式业务、改模型或调整协议。实际处理方式以现场题目和真实图像为准。

## 9. 进一步推测：目标身份、遮挡、坐标与时序变化

本节继续补充第6节之外需要单独处理的情况。**它们是准备方向，不表示会出题，也不表示已实现。** 其中一些变化属于选择规则、标定或协议，增加OpenCV滤波并不能解决。

### 9.1 目标身份与选择方式改变

| 新变化 | 可以准备的方法 | 本项目要查的位置/限制 |
| --- | --- | --- |
| 同一种颜色出现多个物块，要求全报或选第k个 | 保留实例列表；按题目指定的x、y、距离或区域排序，再分配身份 | 查`communication/protocol.py`的物块编码与上游去重；现有0x71按类别输出，不是任意实例列表；仅放宽检测数量不够 |
| 目标按“左中右”“上排第二个”编号 | 先分行/分列，再按行内位置排序；透视强时先建立场地平面坐标 | 直接对全体点按y排序，可能把两排交错；行间距离阈值也随分辨率变化 |
| 要选离指定点最近、最大、最靠下或某区域内的目标 | `pointPolygonTest`区域筛选，随后按明确评分选候选 | 最近于图像参考点不等于离相机最近；最大投影面积也需物体真实尺寸相同等前提 |
| 指定颜色顺序、组合或相对位置，例如红在绿左边 | 先识别各目标，再验证颜色身份和相对几何；多候选时比较合法组合 | 这是结果级关系判断，不要仅改HSV；同色重复、缺目标、近似并列要定义拒绝条件 |
| 物块贴数字、字母或方向符号 | 先定位物块ROI，再二值化/矫正；固定字体可准备模板比对，复杂文字需离线OCR资产 | 当前工具没有OCR；`matchTemplate`依赖尺度、旋转与模板，不能当通用文字识别；需赛前备齐依赖/模板 |
| 颜色不变，但按纹理、图案或正反面区分 | 规则图案可做模板/特征点匹配，颜色仍可用于缩小候选区域 | 对纯色无纹理物体，特征点不足；新类别可能需要模型适配，不要仅改类别名或哈希绑定 |

### 9.2 目标边界、孔洞和可见性改变

| 新变化 | 可以准备的方法 | 失败边界 |
| --- | --- | --- |
| 两个同色物块靠在一起，轮廓合并 | 轻微细桥可尝试开运算；明显独立峰可试距离变换加标记分水岭 | 腐蚀可能抹掉小物块；分水岭需可靠种子，不能保证拆开完全遮挡的目标；本速查未封装分水岭 |
| 一个物块被黑线/阴影分成多个区域 | 小缝闭运算，或结合颜色、相邻边界与已有检测框合并 | 核过大会把真正相邻的两个物块合成一个；先观察mask再调核 |
| 圆盘换成圆环，要求数孔或按孔洞识别 | 使用`findContours`的`RETR_CCOMP`或`RETR_TREE`读取父子关系 | 现有`find_blobs`为`RETR_EXTERNAL`，不会返回孔洞；边缘断裂会使“孔”与外背景连通 |
| 目标一部分出画，仍要求中心或角度 | 检查是否触边；有已知几何时可拟合可见边/弧，并设置支持率和退化门限 | 可见区域质心会偏；完整目标中心可能无法唯一恢复，不应把残片框中心当真值 |
| 三物块只剩两个可见，但仍要求三角形方向 | 仅在尺寸、构型、点身份和朝向分支已有约束时使用几何推断 | 两点可能对应多个姿态；当前0x61要求三物块单帧有效，缺目标应失败，不能自动补造第三点 |
| 背景、夹具或反光中出现同色/同形干扰 | 场地ROI、多边形区域、尺寸、邻接关系和多个几何约束联合筛选 | 单独“最大轮廓”“最高置信度”都可能选到背景；不要以跨帧旧结果掩盖本帧歧义 |

### 9.3 坐标、测量含义与运动状态改变

| 新变化 | 可以准备的方法 | 必须明确的定义 |
| --- | --- | --- |
| 相机旋转90°/180°或画面水平镜像 | `cv2.rotate`/`cv2.flip`，并统一变换点、框、ROI、参考点及角度 | 是只翻转网页预览，还是翻转算法输入？只改预览不应改变MCU坐标；具体公式见第10.3节 |
| 要求箭头正反方向、0～360°绝对朝向 | 使用有序点或方向标记，按`atan2`计算有向角 | `line_angle`的[-90,90)会丢失180°方向；无方向标记的对称图案可能无法判正反 |
| 圆心偏差改成到边缘的距离、两物块间距或夹角 | `pointPolygonTest`有符号距离、点间欧氏距离、点积/叉积求夹角 | 点到轮廓距离与点到拟合直线距离不同；题目要像素、毫米还是投影距离需先确认 |
| 像素改成毫米，或要求真实长宽/距离 | 同一已知平面可标定单应矩阵并变换点；固定平面也可在有效区域标定尺度 | 不能在未知深度下全图统一乘“毫米/像素”；离开标定平面的物体仍有误差；测高/测深需额外几何或传感信息 |
| 测量参考从画面中心换成圆盘中心/标靶中心 | 目标点与参考点必须在同一帧、同一坐标系，计算两者差 | 不要用当前目标配上一帧圆心；任一点无效就不生成该测量 |
| 转盘未停，要求运动方向、角速度或到位时刻 | 条件允许时用目标关联、光流或带身份点的角度序列及时间差 | 当前无雷达0x61是静止单帧测角；方向估计需新时序规则；对称物体会出现角度混叠 |
| 要求“收到命令后立刻测量”，且不允许旧图 | 保留请求时间、帧序号和采集时间，查缓冲/预取，使用符合规则的新帧 | 新处理结果不一定来自新曝光；read时间不能证明曝光时刻，严格同步需核对硬件能力；当前规则不能私加多帧等待 |
| 报文由一次回复改成持续输出，或要求失败也回复 | 明确单次请求、会话持续时间、有效标记、超时和停止条件 | 这是状态机/通信变化；不在图像函数里反复发串口；必须同步MCU字段与单位 |

## 10. 易混淆题型的可复制片段

以下继续使用原有`image`或已有候选；仅演示局部方法，没有接入正式业务。需要分水岭、OCR、跟踪或平面标定的题型，表中只列准备方向，当前21个工具函数没有自动提供这些完整能力。

### 10.1 同色多目标：按指定参考点选最近的一个

```python
from opencv_helpers import hsv_mask, find_blobs

mask = hsv_mask(image, [((20, 80, 60), (35, 255, 255))])
blobs = find_blobs(mask, min_area=300)
reference = (image.shape[1] / 2, image.shape[0] / 2)  # 可换成题目给定参考点
chosen = min(blobs, key=lambda b: (b["center"][0] - reference[0])**2
                                + (b["center"][1] - reference[1])**2,
             default=None)
# 若需要全部目标，则保留blobs，不调用largest_blob，也不要按颜色只留一项。
```

这只按图像距离选择，不表示三维距离最近。接近并列时应按题意增加容差并拒绝歧义，不能依赖轮廓返回顺序决定身份。若要计数，先确认是否存在粘连、裁边或同一目标被分裂。

### 10.2 数孔洞：读取外轮廓的直接子轮廓

```python
import cv2

# mask：目标为255，背景和孔洞为0；最好先限制到单个目标ROI。
contours, hierarchy = cv2.findContours(mask.copy(), cv2.RETR_CCOMP,
                                      cv2.CHAIN_APPROX_SIMPLE)
objects_with_holes = []
if hierarchy is not None:
    for index, contour in enumerate(contours):
        if hierarchy[0, index, 3] != -1 or cv2.contourArea(contour) < 300:
            continue
        hole_count = 0
        child = int(hierarchy[0, index, 2])
        while child != -1:
            if cv2.contourArea(contours[child]) >= 30:
                hole_count += 1
            child = int(hierarchy[0, child, 0])
        objects_with_holes.append((index, hole_count))
```

这里统计直接孔洞，不把“黑环、白环、黑环”的所有嵌套层数等同于孔数；复杂同心环需`RETR_TREE`逐级解释。阈值及反光可能制造假孔，孔与外背景连通时也不会作为闭孔被统计。

### 10.3 镜像/旋转：先明确原图坐标与新图坐标

以像素中心索引为准，原图宽W、高H，坐标范围x为0～W-1、y为0～H-1：

| 变换 | OpenCV操作 | 原点(x,y)映射到新点 | 新图宽高 |
| --- | --- | --- | --- |
| 水平镜像 | `cv2.flip(image, 1)` | `(W-1-x, y)` | W,H |
| 垂直镜像 | `cv2.flip(image, 0)` | `(x, H-1-y)` | W,H |
| 顺时针90° | `cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)` | `(H-1-y, x)` | H,W |
| 180° | `cv2.rotate(image, cv2.ROTATE_180)` | `(W-1-x, H-1-y)` | W,H |

点变换后，再对**新图中同样变换过的参考点**求dx/dy。当前通用工具使用W/2、H/2作参考，和像素网格对称中心(W-1)/2、(H-1)/2存在半像素差；镜像后简单取dx反号可能产生一个像素差，不能混用两种约定。若检测框采用连续边界坐标而非像素中心索引，需按其定义变换四角并重建边界，不能直接照搬点公式。

### 10.4 有向角：保留正反方向

```python
import math

# p_tail、p_head必须由箭头/颜色身份等规则确定首尾，而不是随意按x排序。
p_tail, p_head = (100, 80), (80, 100)
vx, vy = p_head[0] - p_tail[0], p_head[1] - p_tail[1]
heading_deg = None
if math.hypot(vx, vy) > 1e-6:
    heading_deg = math.degrees(math.atan2(vy, vx)) % 360
```

这里图像x向右、y向下，因此显示为顺时针正角；若题目要求笛卡尔坐标逆时针正角，需要先统一y轴和零方向。不要直接把0～360°值装入当前α的int16百分之一度字段：359.99°对应35999，已超有符号int16上限32767；应与MCU共同确定范围、缩放或字段类型。

## 11. 出题后先确定的六项规格

1. **要找什么**：颜色/类别/形状/文字，单个、多个还是特定组合？是否有重复同类目标？
2. **要测哪里**：框中心、质心、圆心、某条边、角点还是孔中心？参考点是什么？
3. **坐标与单位**：原图或缩放图、图像或场地坐标，像素或毫米，角度是有向还是无向？
4. **何时测**：静止单帧、命令后新帧、多帧稳定还是持续跟踪？允许多大延迟？
5. **什么算失败**：缺目标、多解、遮挡、出画、几何退化分别如何处理？能否重试？
6. **怎么交给MCU**：输出数量、目标身份、字段/符号/比例、无效状态、一次或持续回复是否改变？

备赛时可优先练习四组：**多实例选择、轮廓层级、坐标变换、有向角**。它们与已有21个函数的边界直接相关，容易用少量离线图验证。需要物理尺寸、缺失点补全或正反辨识时，先确认信息是否足够，再选算法。
