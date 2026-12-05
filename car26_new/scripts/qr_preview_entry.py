# Purpose: keep the deployed QR camera and decoder running for interactive preview without MCU transmission.
import argparse
from pathlib import Path
from car26.runtime_output import runtime_output
import json
import signal
import threading
import time

from car26.camera.module import CameraModule
from car26.camera.preview import QrPreviewState
from car26.config import load_config
from car26.hmi.module import HmiModule
from car26.telemetry import Telemetry


# ***
# 函数名字：main
# 函数作用：开启已部署二维码识别与网页预览，最多运行一小时，退出时释放设备。
# 参数意义与范围：无；通过命令行选择work/debug，使用当前board.json相机与网页配置，不创建通信或物块模块。
# ***
def main():
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description='QR-only recognition, no UART; bounded to one hour')
    parser.add_argument('--mode', choices=('work', 'debug'), default='work')
    parser.add_argument('--check', '--check-files', action='store_true')
    args = parser.parse_args()
    config = load_config(root/'config/board.json', args.mode)
    if not Path(config.data['cameras']['qr']['device']).exists():
        raise RuntimeError('QR_CAMERA_NOT_FOUND')
    if args.check:
        print('QR_TEST_CHECK_OK')
        return
    with runtime_output(args.mode, root):
        run_preview(config)


# ***
# 函数名字：run_preview
# 函数作用：运行最长一小时的扫码循环，退出时释放相机和网页资源。
# 参数意义与范围：config：已校验的项目Configuration实例，mode为work或debug。
# ***
def run_preview(config):
    config.data['recording']['enabled'] = False
    telemetry = Telemetry()
    camera = CameraModule(config, telemetry)
    results = QrPreviewState(telemetry)
    hmi = HmiModule(config.data['hmi'], telemetry, qr_reset=results.reset, mode=config.mode)
    stopped = threading.Event()

    # ***
    # 函数名字：request_stop
    # 函数作用：接收终端停止信号并请求关闭当前扫码预览。
    # 参数意义与范围：
    #   number：操作系统信号编号，仅注册SIGINT和SIGTERM。
    #   frame：当前Python调用栈帧或None，不读取。
    # ***
    def request_stop(number, frame):
        stopped.set()

    for number in (signal.SIGINT, signal.SIGTERM):
        signal.signal(number, request_stop)
    deadline = time.monotonic() + 3600
    latest_sequence, ready = None, False
    last_frame = time.monotonic()
    telemetry.update('application', state='qr_preview', mode='QR recognition only')
    try:
        hmi.start()
        camera.switch('qr')
        while not stopped.is_set() and time.monotonic() < deadline:
            now = time.monotonic()
            try:
                frame = camera.result()
                if frame is not None and frame.sequence != latest_sequence:
                    if now-frame.timestamp > config.data['mission']['sensor_timeout_s']:
                        raise RuntimeError('QR_PREVIEW_FRAME_STALE')
                    latest_sequence, last_frame = frame.sequence, now
                    telemetry.update('application', state='qr_preview', error=None)
                    if not ready:
                        print(json.dumps({'status':'ready','preview':'/camera/qr',
                                          'width':frame.width,'height':frame.height,'maximum_seconds':3600}),flush=True)
                        ready = True
                    if results.observe(frame):
                        print(json.dumps({'event':'qr_recognized','text':frame.qr_text},ensure_ascii=False),flush=True)
                if now-last_frame > config.data['mission']['sensor_timeout_s']:
                    raise RuntimeError('QR_PREVIEW_STREAM_STALE')
            except RuntimeError as error:
                # 预览诊断页保持在线；不将相机错误伪装为成功，也不擅自重开设备。
                telemetry.update('application', state='qr_preview_camera_error', error=str(error))
                stopped.wait(.1)
                continue
            stopped.wait(.02)
    finally:
        try:
            camera.close()
        finally:
            hmi.close()
        print('QR_PREVIEW_STOPPED',flush=True)


if __name__ == '__main__':
    main()
