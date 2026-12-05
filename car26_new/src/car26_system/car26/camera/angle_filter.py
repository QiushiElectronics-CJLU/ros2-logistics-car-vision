# Purpose: Kalman-filter only the YOLO coarse line angle, respecting its 180-degree period.
import math


class AngleKalman:
    # ***
    # 函数名字：__init__
    # 函数作用：创建一维随机游走角度卡尔曼滤波器，使用真实帧间隔预测协方差。
    # 参数意义与范围：
    #   self：当前AngleKalman实例。
    #   process_variance：每秒过程噪声方差，有限正数，单位度平方/秒，默认3。
    #   measurement_variance：观测噪声方差，有限正数，单位度平方，默认1。
    #   maximum_gap_s：连续观测允许的最大间隔，有限正秒数，默认1；超出后重新初始化。
    # ***
    def __init__(self, process_variance=3.0, measurement_variance=1.0, maximum_gap_s=1.0):
        if any(not math.isfinite(v) or v <= 0 for v in
               (process_variance, measurement_variance, maximum_gap_s)):
            raise ValueError('INVALID_ANGLE_KALMAN_SETTINGS')
        self.process_variance = process_variance
        self.measurement_variance = measurement_variance
        self.maximum_gap_s = maximum_gap_s
        self.reset()

    # ***
    # 函数名字：reset
    # 函数作用：清除旧角度与时间，下一次有效观测直接作为初值。
    # 参数意义与范围：self：当前AngleKalman实例。
    # ***
    def reset(self):
        self.angle = None
        self.timestamp = None
        self.variance = self.measurement_variance

    # ***
    # 函数名字：update
    # 函数作用：融合本帧粗定位角度，按180度周期选择最短创新量，无观测时不预测输出。
    # 参数意义与范围：
    #   self：当前AngleKalman实例。
    #   angle：当前原始连线角度，[-90,90)度有限实数；None或非有限值清空并返回None。
    #   timestamp：当前帧read开始的单调时间，有限非负秒数；非递增时间重新初始化。
    # ***
    def update(self, angle, timestamp):
        if (angle is None or not math.isfinite(angle) or not math.isfinite(timestamp)
                or timestamp < 0):
            self.reset()
            return None
        if (self.angle is None or timestamp <= self.timestamp
                or timestamp-self.timestamp > self.maximum_gap_s):
            self.angle = angle
            self.variance = self.measurement_variance
        else:
            predicted = self.variance + self.process_variance*(timestamp-self.timestamp)
            gain = predicted / (predicted+self.measurement_variance)
            innovation = (angle-self.angle+90) % 180-90
            self.angle = (self.angle+gain*innovation+90) % 180-90
            self.variance = (1-gain)*predicted
        self.timestamp = timestamp
        return self.angle
