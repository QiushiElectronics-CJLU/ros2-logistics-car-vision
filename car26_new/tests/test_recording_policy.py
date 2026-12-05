# Purpose: exercise real camera loops with fake devices to enforce the work-mode recording ban.
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np

from car26.camera.module import CameraModule
from car26.camera.modes import object_capture_settings
from car26.config import load_config
from car26.telemetry import Telemetry

ROOT = Path(__file__).resolve().parents[1]


class RecordingPolicyTests(unittest.TestCase):
    # ***
    # 函数名字：test_work_never_records_any_role_and_debug_respects_switch
    # 函数作用：真实执行三类相机的单帧循环，验证work不创建目录或录像器且debug仍遵守录像开关。
    # 参数意义与范围：self：当前测试实例；不使用真实相机、UART或推理模型。
    # ***
    def test_work_never_records_any_role_and_debug_respects_switch(self):
        for role in ("qr", "object", "prescan"):
            for mode, enabled in (("work", True), ("work", False), ("debug", True), ("debug", False)):
                with self.subTest(role=role, mode=mode, enabled=enabled), tempfile.TemporaryDirectory() as directory:
                    config = load_config(ROOT / "config/legacy_camera.json", mode)
                    destination = Path(directory) / "video"
                    config.data["recording"].update(enabled=enabled, directory=str(destination))
                    config.data["hmi"]["enabled"] = False
                    module = CameraModule(config, Telemetry())
                    settings = config.data["cameras"][role]
                    if role == "object":
                        settings = object_capture_settings(settings, "block")
                    image = np.zeros((settings["height"], settings["width"], 3), dtype=np.uint8)
                    capture = Mock()

                    # ***
                    # 函数名字：read_once
                    # 函数作用：返回一帧后通知循环退出，仍允许当前帧完成录像门控及结果发布。
                    # 参数意义与范围：无；返回当前角色尺寸的人工图像。
                    # ***
                    def read_once():
                        module.stop_event.set()
                        return True, image

                    capture.read.side_effect = read_once
                    detector = Mock(supports_prefetch=False, metrics={})
                    detector.detect.return_value = []
                    with patch.object(module, "_open_capture", return_value=capture), \
                         patch.object(module, "_stream_controls"), \
                         patch.object(module, "_decode_qr", return_value=""), \
                         patch("car26.camera.module.BpuDetector", return_value=detector), \
                         patch("cv2.VideoWriter") as writer:
                        module._capture(role)
                    self.assertIsNone(module.error)
                    self.assertIsNotNone(module.latest)
                    self.assertEqual(module.latest.role, role)
                    if mode == "debug" and enabled:
                        writer.assert_called_once()
                        writer.return_value.write.assert_called_once()
                        writer.return_value.release.assert_called_once()
                        self.assertTrue(destination.is_dir())
                    else:
                        writer.assert_not_called()
                        self.assertFalse(destination.exists())
                    capture.release.assert_called_once()

    # ***
    # 函数名字：test_default_entry_starts_qr_flow_and_explicit_object_is_preserved
    # 函数作用：在隔离目录通过假的python3运行真实Bash入口，验证默认扫码入口与显式物块入口。
    # 参数意义与范围：self：当前测试实例；仅Linux执行，不导入应用、不打开设备。
    # ***
    @unittest.skipUnless(sys.platform.startswith("linux"), "Bash entry verification runs on the board")
    def test_default_entry_starts_qr_flow_and_explicit_object_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            shutil.copy2(ROOT / "start.sh", project / "start.sh")
            tools = project / "bin"
            tools.mkdir()
            interpreter = tools / "python3"
            interpreter.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n', encoding="utf-8")
            interpreter.chmod(0o755)
            environment = {**os.environ, "PATH": str(tools) + os.pathsep + os.environ["PATH"]}
            for args, suffix in (([], "projects/without_radar/config/board.json"), (["object"], "config/board-object.json")):
                run = subprocess.run(["bash", str(project / "start.sh"), *args, "--check"],
                                     env=environment, capture_output=True, text=True, timeout=5)
                self.assertEqual(run.returncode, 0, run.stderr)
                values = run.stdout.splitlines()
                self.assertEqual(values[values.index("--config") + 1], str(project / suffix))
