# 用途：断网现场可复制的OpenCV单功能工具；不打开设备、不修改项目业务或串口协议。
"""输入彩色图默认uint8 BGR；二值图uint8，背景0、前景255；坐标为(x,y)。"""

import math
import cv2
import numpy as np


# ***
# 函数名字：resize_keep
# 函数作用：等比例缩放到指定宽度，不补边。
# 参数意义与范围：image：非空图像；width：目标宽度，正整数。
# ***
def resize_keep(image, width):
    if width <= 0:
        raise ValueError("width必须大于0")
    height = max(1, round(image.shape[0] * width / image.shape[1]))
    interpolation = cv2.INTER_AREA if width < image.shape[1] else cv2.INTER_LINEAR
    return cv2.resize(image, (width, height), interpolation=interpolation)


# ***
# 函数名字：crop_roi
# 函数作用：裁剪矩形ROI并返回副本及原图偏移，避免后续画图修改原图。
# 参数意义与范围：image：非空图像；roi：(x,y,w,h)整数，w/h正数且矩形完全在图内。
# ***
def crop_roi(image, roi):
    x, y, w, h = map(int, roi)
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > image.shape[1] or y + h > image.shape[0]:
        raise ValueError("ROI越界或尺寸无效")
    return image[y:y + h, x:x + w].copy(), (x, y)


# ***
# 函数名字：to_gray
# 函数作用：将BGR图转为灰度，灰度输入则复制。
# 参数意义与范围：image：非空BGR三通道图或二维灰度图。
# ***
def to_gray(image):
    return image.copy() if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


# ***
# 函数名字：gaussian_blur
# 函数作用：高斯平滑以抑制小噪声。
# 参数意义与范围：image：非空图像；ksize：正奇数核边长，常用3或5。
# ***
def gaussian_blur(image, ksize=5):
    if ksize <= 0 or ksize % 2 == 0:
        raise ValueError("ksize必须为正奇数")
    return cv2.GaussianBlur(image, (ksize, ksize), 0)


# ***
# 函数名字：binary_mask
# 函数作用：灰度阈值分割，threshold=None时自动使用Otsu。
# 参数意义与范围：gray：uint8二维灰度图；threshold：None或0～255阈值；invert：是否使暗区域成为前景。
# ***
def binary_mask(gray, threshold=None, invert=False):
    flag = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
    if threshold is None:
        flag |= cv2.THRESH_OTSU
    return cv2.threshold(gray, 0 if threshold is None else threshold, 255, flag)[1]


# ***
# 函数名字：adaptive_mask
# 函数作用：局部自适应阈值分割以处理缓慢变化的不均匀照明。
# 参数意义与范围：gray：uint8二维灰度图；block_size：大于1的奇数邻域；c：有限偏移量；invert：暗区域是否为前景。
# ***
def adaptive_mask(gray, block_size=31, c=5, invert=False):
    if block_size <= 1 or block_size % 2 == 0:
        raise ValueError("block_size必须是大于1的奇数")
    flag = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, flag, block_size, c)


# ***
# 函数名字：hsv_mask
# 函数作用：按一个或多个HSV区间提取颜色，结果取并集。
# 参数意义与范围：bgr：uint8 BGR图；ranges：非空(lower,upper)列表，每个端点为(H,S,V)，H为0～179，S/V为0～255且下界不大于上界。
# ***
def hsv_mask(bgr, ranges):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mask = np.zeros(bgr.shape[:2], dtype=np.uint8)
    for lower, upper in ranges:
        part = cv2.inRange(hsv, np.array(lower, dtype=np.uint8), np.array(upper, dtype=np.uint8))
        mask = cv2.bitwise_or(mask, part)
    return mask


# ***
# 函数名字：morph_mask
# 函数作用：执行一次选定的形态学处理。
# 参数意义与范围：mask：uint8二值图；operation：open去小噪点、close补小缝、erode腐蚀或dilate膨胀；ksize：正整数核边长；iterations：正整数迭代次数。
# ***
def morph_mask(mask, operation="open", ksize=3, iterations=1):
    operations = {"open": cv2.MORPH_OPEN, "close": cv2.MORPH_CLOSE,
                  "erode": cv2.MORPH_ERODE, "dilate": cv2.MORPH_DILATE}
    if ksize <= 0 or iterations <= 0 or operation not in operations:
        raise ValueError("形态学参数无效")
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))
    return cv2.morphologyEx(mask, operations[operation], kernel, iterations=iterations)


# ***
# 函数名字：canny_edges
# 函数作用：提取灰度图边缘，不自动平滑。
# 参数意义与范围：gray：uint8二维灰度图；low/high：非负阈值，low不大于high。
# ***
def canny_edges(gray, low=50, high=150):
    return cv2.Canny(gray, low, high)


# ***
# 函数名字：find_blobs
# 函数作用：提取外轮廓，按面积过滤，返回从大到小的区域列表。
# 参数意义与范围：mask：uint8二值图；min_area：非负最小轮廓面积；max_area：None或不小于min_area的最大面积。
# ***
def find_blobs(mask, min_area=100, max_area=None):
    contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    blobs = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_area or (max_area is not None and area > max_area):
            continue
        moments = cv2.moments(contour)
        if moments["m00"] <= 0:
            continue
        center = (moments["m10"] / moments["m00"], moments["m01"] / moments["m00"])
        blobs.append({"contour": contour, "area": float(area), "center": center,
                      "bbox": cv2.boundingRect(contour)})
    return sorted(blobs, key=lambda item: item["area"], reverse=True)


# ***
# 函数名字：largest_blob
# 函数作用：返回最大有效区域，未检出返回None。
# 参数意义与范围：mask：uint8二值图；min_area：非负最小轮廓面积。
# ***
def largest_blob(mask, min_area=100):
    blobs = find_blobs(mask, min_area)
    return blobs[0] if blobs else None


# ***
# 函数名字：rotated_box
# 函数作用：计算轮廓的最小外接旋转矩形，返回四顶点，不解释OpenCV角度约定。
# 参数意义与范围：contour：非空OpenCV轮廓数组，形状为(N,1,2)，N至少3。
# ***
def rotated_box(contour):
    return cv2.boxPoints(cv2.minAreaRect(contour)).astype(np.float32)


# ***
# 函数名字：circle_score
# 函数作用：计算轮廓圆度4πA/P²，越接近1通常越圆，零周长返回0。
# 参数意义与范围：contour：非空OpenCV轮廓数组。
# ***
def circle_score(contour):
    perimeter = cv2.arcLength(contour, True)
    return 4 * math.pi * cv2.contourArea(contour) / perimeter ** 2 if perimeter > 0 else 0.0


# ***
# 函数名字：detect_circles
# 函数作用：霍夫圆检测，返回浮点(x,y,r)列表，未检出返回空列表。
# 参数意义与范围：gray：平滑后的uint8灰度图；min_radius/max_radius：像素半径，0为OpenCV默认；min_distance：正数圆心最小间距；edge_threshold：正数Canny高阈值；vote_threshold：正数圆心投票阈值，越低越易检出。
# ***
def detect_circles(gray, min_radius=5, max_radius=100, min_distance=20,
                   edge_threshold=100, vote_threshold=30):
    circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp=1, minDist=min_distance,
                               param1=edge_threshold, param2=vote_threshold,
                               minRadius=min_radius, maxRadius=max_radius)
    return [] if circles is None else [tuple(map(float, circle)) for circle in circles[0]]


# ***
# 函数名字：center_offset
# 函数作用：计算点相对图像几何中心的偏差，向右dx为正、向下dy为正。
# 参数意义与范围：point：当前图像坐标(x,y)；image_shape：图像shape，前两项为正整数height,width；返回浮点像素偏差。
# ***
def center_offset(point, image_shape):
    height, width = image_shape[:2]
    return float(point[0] - width / 2), float(point[1] - height / 2)


# ***
# 函数名字：line_angle
# 函数作用：计算无向连线相对图像水平轴的角度，归一化到[-90,90)，图像坐标向下为正。
# 参数意义与范围：p1/p2：同一坐标系的两个不同点(x,y)，有限像素值；重合点抛ValueError。
# ***
def line_angle(p1, p2):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    if math.hypot(dx, dy) < 1e-9:
        raise ValueError("两个点重合，方向未定义")
    return (math.degrees(math.atan2(dy, dx)) + 90) % 180 - 90


# ***
# 函数名字：draw_blob
# 函数作用：在副本上绘制区域轮廓与质心并返回，不修改输入图。
# 参数意义与范围：bgr：uint8 BGR图；blob：find_blobs返回的一项或None；color：三个0～255整数的BGR颜色；thickness：正整数线宽。
# ***
def draw_blob(bgr, blob, color=(0, 255, 0), thickness=2):
    output = bgr.copy()
    if blob is not None:
        cv2.drawContours(output, [blob["contour"]], -1, color, thickness)
        center = tuple(int(round(value)) for value in blob["center"])
        cv2.drawMarker(output, center, color, cv2.MARKER_CROSS, 16, thickness)
    return output


# ***
# 函数名字：enhance_gray
# 函数作用：用CLAHE增强灰度局部对比度，返回新图。
# 参数意义与范围：gray：非空uint8二维灰度图；clip_limit：正数对比度裁剪参数，常用2.0；grid_size：两个正整数，表示水平/垂直分块数量而非像素尺寸。
# ***
def enhance_gray(gray, clip_limit=2.0, grid_size=(8, 8)):
    if clip_limit <= 0 or len(grid_size) != 2 or min(grid_size) <= 0:
        raise ValueError("CLAHE参数无效")
    return cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=grid_size).apply(gray)


# ***
# 函数名字：polygon_vertices
# 函数作用：将闭合轮廓近似为多边形，返回按轮廓顺序排列的顶点。
# 参数意义与范围：contour：非空OpenCV轮廓数组；epsilon_ratio：大于0且小于1的周长比例，常用0.02；返回(N,2)顶点数组，零周长返回空数组。
# ***
def polygon_vertices(contour, epsilon_ratio=0.02):
    if not 0 < epsilon_ratio < 1:
        raise ValueError("epsilon_ratio必须在(0,1)内")
    perimeter = cv2.arcLength(contour, True)
    if perimeter <= 0:
        return np.empty((0, 2), dtype=np.float32)
    return cv2.approxPolyDP(contour, epsilon_ratio * perimeter, True).reshape(-1, 2)


# ***
# 函数名字：fit_ellipse
# 函数作用：拟合单个轮廓的椭圆，点不足、共线或拟合失败返回None，不进行目标选择。
# 参数意义与范围：contour：OpenCV轮廓数组；有效拟合至少5个有限且不共线的点；返回((cx,cy),(直径1,直径2),OpenCV角度)，角度不等于项目偏转角α。
# ***
def fit_ellipse(contour):
    points = np.asarray(contour, dtype=np.float32).reshape(-1, 2)
    if len(points) < 5 or not np.isfinite(points).all():
        return None
    if np.linalg.matrix_rank(points - points.mean(axis=0)) < 2:
        return None
    try:
        result = cv2.fitEllipse(points.reshape(-1, 1, 2))
    except cv2.error:
        return None
    center, diameters, angle = result
    if not np.isfinite((*center, *diameters, angle)).all() or min(diameters) <= 0:
        return None
    return result


# ***
# 函数名字：detect_line_segments
# 函数作用：用概率霍夫变换提取直线段，未检出返回空列表。
# 参数意义与范围：edges：uint8二维边缘图；threshold：正整数投票门限；min_length：正数最短线段像素长度；max_gap：非负最大断裂间距像素；返回(x1,y1,x2,y2)整数元组列表，不保证排序。
# ***
def detect_line_segments(edges, threshold=30, min_length=40, max_gap=10):
    if threshold <= 0 or min_length <= 0 or max_gap < 0:
        raise ValueError("霍夫直线参数无效")
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold,
                            minLineLength=min_length, maxLineGap=max_gap)
    return [] if lines is None else [tuple(map(int, line)) for line in lines.reshape(-1, 4)]
