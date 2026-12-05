# Purpose: receive the existing UART7 HWT101 WIT stream and expose timestamped relative Z yaw.
from collections import deque
import math
import struct
import threading
import time


class WitParser:
    # ***
    # 函数名字：__init__
    # 函数作用：创建有界WIT接收缓冲及校验统计，不发送传感器配置指令。
    # 参数意义与范围：self：当前解析器实例。
    # ***
    def __init__(self):
        self.buffer = bytearray()
        self.bad_checksums = 0

    # ***
    # 函数名字：feed
    # 函数作用：解析任意分片WIT十一字节帧，只返回设备真实提供的Z角度及角速度。
    # 参数意义与范围：self：当前实例；chunk：一次最多8192字节的UART接收内容。
    # ***
    def feed(self, chunk):
        if len(chunk) > 8192:
            raise ValueError('GYRO_CHUNK_TOO_LARGE')
        self.buffer.extend(chunk)
        result = []
        while len(self.buffer) >= 11:
            if self.buffer[0] != 0x55:
                del self.buffer[0]
                continue
            if not 0x50 <= self.buffer[1] <= 0x5f:
                del self.buffer[0]
                continue
            packet = self.buffer[:11]
            if (sum(packet[:10]) & 255) != packet[10]:
                self.bad_checksums += 1
                del self.buffer[0]
                continue
            del self.buffer[:11]
            kind = packet[1]
            if kind in (0x52, 0x53):
                raw = struct.unpack_from('<h', packet, 6)[0]
                result.append(('yaw_deg' if kind == 0x53 else 'rate_dps', raw/32768*(180 if kind == 0x53 else 2000)))
        return result


class YawHistory:
    # ***
    # 函数名字：__init__
    # 函数作用：保存有界的解缠绕角度历史，以支持雷达扫描起始时间插值。
    # 参数意义与范围：self：当前实例；maximum_gap_s：连续角度样本最大允许间隔，正秒数。
    # ***
    def __init__(self, maximum_gap_s=.1):
        self.maximum_gap = maximum_gap_s
        self.samples = deque(maxlen=1024)
        self.last_raw = None
        self.generation = 0

    # ***
    # 函数名字：add
    # 函数作用：对±180度跨界解缠绕；数据断流后增加代数并清空旧连续区间。
    # 参数意义与范围：self：当前实例；timestamp：非负单调秒；yaw_deg：有限传感器角度。
    # ***
    def add(self, timestamp, yaw_deg):
        if not all(math.isfinite(v) for v in (timestamp, yaw_deg)) or timestamp < 0:
            return False
        if self.samples and timestamp <= self.samples[-1][0]:
            return False
        if self.samples and timestamp-self.samples[-1][0] > self.maximum_gap:
            self.samples.clear()
            self.last_raw = None
            self.generation += 1
        angle = 0 if self.last_raw is None else self.samples[-1][1]+(yaw_deg-self.last_raw+180)%360-180
        self.samples.append((timestamp, angle))
        self.last_raw = yaw_deg
        return True

    # ***
    # 函数名字：at
    # 函数作用：只在连续历史覆盖的时间内插值，不把过期角度或角速度冒充新角度。
    # 参数意义与范围：self：当前实例；timestamp：请求的单调时间秒值。
    # ***
    def at(self, timestamp):
        if not self.samples or not self.samples[0][0] <= timestamp <= self.samples[-1][0]:
            return None
        if timestamp == self.samples[0][0]:
            return self.samples[0][1]
        for first, second in zip(self.samples, list(self.samples)[1:]):
            if first[0] <= timestamp <= second[0]:
                weight = (timestamp-first[0])/(second[0]-first[0])
                return first[1]+weight*(second[1]-first[1])
        return None


class GyroModule:
    # ***
    # 函数名字：__init__
    # 函数作用：创建真实陀螺仪接收模块，尚不打开串口。
    # 参数意义与范围：self：当前实例；settings：UART7设备、波特率、gap_s配置；telemetry：共享状态容器。
    # ***
    def __init__(self, settings, telemetry):
        self.settings, self.telemetry = settings, telemetry
        self.history = YawHistory(settings['gap_s'])
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.thread = None
        self.error = None

    # ***
    # 函数名字：start
    # 函数作用：开启唯一只接收的UART7后台线程，不设置陀螺仪零位或输出率。
    # 参数意义与范围：self：当前实例。
    # ***
    def start(self):
        self.thread = threading.Thread(target=self._receive, name='gyro-uart7')
        self.thread.start()

    # ***
    # 函数名字：_receive
    # 函数作用：独占串口校验WIT数据，只使用0x53实测角度建立航向历史。
    # 参数意义与范围：self：当前实例。
    # ***
    def _receive(self):
        port = None
        try:
            import serial
            port = serial.Serial(self.settings['device'], self.settings['baudrate'], timeout=.02, exclusive=True)
            parser = WitParser()
            while not self.stop.is_set():
                chunk = port.read(min(max(port.in_waiting, 1), 8192))
                now = time.monotonic()
                fields = dict(parser.feed(chunk))
                if 'yaw_deg' in fields:
                    with self.lock:
                        self.history.add(now, fields['yaw_deg'])
                if fields:
                    self.telemetry.update('gyro', state='receiving', **fields, bad_checksums=parser.bad_checksums)
        except Exception as error:
            self.error = str(error)
            self.telemetry.update('gyro', state='failed', error=self.error)
        finally:
            if port is not None:
                port.close()

    # ***
    # 函数名字：angle
    # 函数作用：返回指定扫描时刻的连续角度及连续区间代数，失效时返回None。
    # 参数意义与范围：self：当前实例；timestamp：主机单调时间，非负秒值。
    # ***
    def angle(self, timestamp):
        if self.error:
            return None
        with self.lock:
            value = self.history.at(timestamp)
            return (value, self.history.generation) if value is not None else None

    # ***
    # 函数名字：latest
    # 函数作用：取得起点确认时的最新新鲜角度，保留代数防止跨断流使用旧基准。
    # 参数意义与范围：self：当前实例；now：确认时的主机单调秒。
    # ***
    def latest(self, now):
        if self.error:
            return None
        with self.lock:
            if not self.history.samples or not 0 <= now-self.history.samples[-1][0] <= self.settings['gap_s']:
                return None
            return self.history.samples[-1][1], self.history.generation

    # ***
    # 函数名字：close
    # 函数作用：停止只读线程并等待释放UART7，残留时报告错误。
    # 参数意义与范围：self：当前实例。
    # ***
    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join(2)
            if self.thread.is_alive():
                raise RuntimeError('GYRO_STOP_TIMEOUT')
