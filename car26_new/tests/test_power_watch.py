# Purpose: verify diagnostic evidence handling without accessing real devices.
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("power_watch", Path(__file__).resolve().parents[1] / "scripts/power_watch.py")
WATCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WATCH)


class PowerWatchTests(unittest.TestCase):
    # ***
    # 函数名字：test_usb_disconnect_is_not_undervoltage
    # 函数作用：确保普通USB掉线不被自动诊断成欠压。
    # 参数意义与范围：self：当前测试实例，无外部设备参数。
    # ***
    def test_usb_disconnect_is_not_undervoltage(self):
        self.assertEqual(WATCH.classify_kernel("usb 1-1.1: USB disconnect, device number 9"), "usb_disconnect")
        self.assertEqual(WATCH.classify_kernel("usb 1-1.1: device descriptor read/64, error -71"), "usb_error")
        self.assertEqual(WATCH.classify_kernel("Under-voltage detected"), "undervoltage_reported")
        self.assertEqual(WATCH.classify_kernel("usb 1-1-port1: over-current condition"), "overcurrent_reported")

    # ***
    # 函数名字：test_pvt_scaling_and_unverified_rail
    # 函数作用：验证内部电压单位转换、通道标签及非5V属性，忽略不可用的传感器读数。
    # 参数意义与范围：self：当前测试实例，无外部设备参数。
    # ***
    def test_pvt_scaling_and_unverified_rail(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory) / "hwmon0"
            base.mkdir()
            for name, value in {"name": "pvt", "in0_input": "800", "in1_input": "bad", "temp1_input": "47000"}.items():
                (base / name).write_text(value)
            rows = WATCH.read_sensors(Path(directory))
            self.assertEqual(len(rows), 2)
            voltage = next(row for row in rows if row["unit"] == "V")
            self.assertEqual(voltage["value"], 0.8)
            self.assertEqual(voltage["rail"], "soc_internal")

    # ***
    # 函数名字：test_journal_cursor_and_historical_events
    # 函数作用：区分启动前的历史故障与本次监控新故障，保持增量游标。
    # 参数意义与范围：self：当前测试实例，无外部设备参数。
    # ***
    def test_journal_cursor_and_historical_events(self):
        row = {"MESSAGE": "usb 1-1: USB disconnect", "__CURSOR": "cursor-1", "__REALTIME_TIMESTAMP": "1000000", "__MONOTONIC_TIMESTAMP": "5000"}
        run = subprocess.CompletedProcess([], 0, json.dumps(row) + "\n-- cursor: cursor-1\n", "")
        with patch.object(WATCH.subprocess, "run", return_value=run):
            cursor, events, error = WATCH.kernel_events(None)
            self.assertEqual(cursor, "cursor-1")
            self.assertTrue(events[0]["history"])
            self.assertIsNone(error)
            _, events, _ = WATCH.kernel_events("cursor-0")
            self.assertFalse(events[0]["history"])

    # ***
    # 函数名字：test_journal_failure_is_not_silently_clean
    # 函数作用：日志读取失败时保留错误和旧游标，避免假装没有故障。
    # 参数意义与范围：self：当前测试实例，无外部设备参数。
    # ***
    def test_journal_failure_is_not_silently_clean(self):
        with patch.object(WATCH.subprocess, "run", side_effect=subprocess.TimeoutExpired("journalctl", 1)):
            cursor, events, error = WATCH.kernel_events("previous")
        self.assertEqual(cursor, "previous")
        self.assertEqual(events, [])
        self.assertTrue(error)

    # ***
    # 函数名字：test_summary_preserves_channel_identity_and_limitations
    # 函数作用：验证不同电压通道分别保留极值，历史断连不算本轮故障且不判断5V正常。
    # 参数意义与范围：self：当前测试实例，无外部设备参数。
    # ***
    def test_summary_preserves_channel_identity_and_limitations(self):
        sensor = {"path": "in0", "driver": "pvt", "label": "in0", "value": 0.8, "unit": "V", "rail": "soc_internal"}
        historical = {"kind": "usb_disconnect", "message": "old", "history": True}
        current = {"kind": "usb_disconnect", "message": "new", "history": False}
        rows = [{"time": "now", "monotonic_s": 1, "sensors": [sensor, {**sensor, "path": "in1", "value": 0.9}], "events": [historical, current]}]
        with tempfile.TemporaryDirectory() as directory:
            result = WATCH.write_summary(Path(directory), rows, False)
            self.assertFalse(result["input_5v_measured"])
            self.assertFalse(result["complete"])
            self.assertEqual(result["observed_event_counts"], {"usb_disconnect": 1})
            self.assertEqual([s["minimum"] for s in result["channels"]], [0.8, 0.9])
            self.assertTrue((Path(directory) / "sensors.csv").is_file())

    # ***
    # 函数名字：test_report_escapes_embedded_logs_and_handles_no_samples
    # 函数作用：保证日志不能结束内嵌数据块执行脚本，空采样仍可生成明确不完整的报告。
    # 参数意义与范围：self：当前测试实例，无外部设备参数。
    # ***
    def test_report_escapes_embedded_logs_and_handles_no_samples(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            summary = WATCH.write_summary(root, [], False)
            self.assertEqual(summary["samples"], 0)
            summary["events"] = [{"kind": "usb_error", "message": "</script><script>alert(1)</script>", "history": True}]
            WATCH.write_report(root, [], summary)
            report = (root / "report.html").read_text(encoding="utf-8")
            self.assertNotIn("</script><script>alert(1)", report)
            self.assertIn("\\u003c/script>", report)


if __name__ == "__main__":
    unittest.main()
