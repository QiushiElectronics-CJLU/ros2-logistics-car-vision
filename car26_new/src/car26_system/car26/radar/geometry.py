# Purpose: bind native three-point circle filtering and gyro-fixed translation matching.
import ctypes
import math
import os
from .processing import point_xy


class RadarGeometry:
    # ***
    # 函数名字：__init__
    # 函数作用：加载当前平台的雷达几何库并声明固定C接口。
    # 参数意义与范围：self：当前实例；library：本项目原生库绝对路径。
    # ***
    def __init__(self, library):
        self.library = ctypes.CDLL(os.environ.get('CAR26_RADAR_GEOMETRY_LIBRARY', str(library)))
        pointer = ctypes.POINTER(ctypes.c_double)
        self.fit = self.library.car26_circle_fit
        self.fit.argtypes = [pointer, ctypes.c_int, ctypes.c_int] + [ctypes.c_double]*5 + [pointer]
        self.fit.restype = ctypes.c_int
        self.match = self.library.car26_translation_match
        self.match.argtypes = [pointer, ctypes.c_int, pointer, ctypes.c_int] + [ctypes.c_double]*4 + [ctypes.c_int, pointer]
        self.match.restype = ctypes.c_int

    # ***
    # 函数名字：circle
    # 函数作用：验证点簇的圆弧形状，不按某个固定直径筛选。
    # 参数意义与范围：self：当前实例；points：最多8192个有限米制坐标；settings：已验证圆拟合参数。
    # ***
    def circle(self, points, settings):
        if len(points) < settings['minimum_points'] or len(points) > 8192:
            return None
        coordinates = (ctypes.c_double*(2*len(points)))(*[v for point in points for v in point])
        output = (ctypes.c_double*6)()
        result = self.fit(coordinates, len(points), settings['iterations'], settings['tolerance_m'],
                          settings['minimum_inlier_ratio'], settings['minimum_arc_deg'],
                          settings['minimum_radius_m'], settings['maximum_radius_m'], output)
        if result < 0:
            raise ValueError('INVALID_CIRCLE_INPUT')
        return dict(x_m=output[0], y_m=output[1], radius_m=output[2], inliers=int(output[3]),
                    rms_m=output[4], arc_deg=output[5]) if result else None

    # ***
    # 函数名字：circles
    # 函数作用：按扫描相邻距离分簇并对每簇进行原生三点RANSAC圆验证。
    # 参数意义与范围：self：当前实例；points：按扫描顺序的ScanPoint序列；settings：圆拟合及cluster_gap_m参数字典。
    # ***
    def circles(self, points, settings):
        groups = []
        for point in points:
            p = point_xy(point)
            if not all(math.isfinite(v) for v in p):
                continue
            if not groups or math.dist(groups[-1][-1], p) > settings['cluster_gap_m']:
                groups.append([])
            groups[-1].append(p)
        if len(groups) > 1 and math.dist(groups[0][0], groups[-1][-1]) <= settings['cluster_gap_m']:
            groups[0] = groups.pop() + groups[0]
        results = []
        for group in groups:
            circle = self.circle(group, settings)
            if circle:
                results.append(circle)
        return results

    # ***
    # 函数名字：translation
    # 函数作用：仅估计平移，航向已由调用者使用陀螺仪固定。
    # 参数意义与范围：self：当前实例；current：已旋转的局部扫描点；reference：地图点；position：上次(x,y)米制位置；settings：关联半径、最大单帧位移、最小匹配数。
    # ***
    def translation(self, current, reference, position, settings):
        a = (ctypes.c_double*(2*len(current)))(*[v for p in current for v in p])
        b = (ctypes.c_double*(2*len(reference)))(*[v for p in reference for v in p])
        output = (ctypes.c_double*4)()
        result = self.match(a, len(current), b, len(reference), *position, settings['association_m'],
                            settings['maximum_step_m'], settings['minimum_pairs'], output)
        if result < 0:
            raise ValueError('INVALID_SCAN_MATCH_INPUT')
        return dict(x_m=output[0], y_m=output[1], rms_m=output[2], pairs=int(output[3])) if result else None
