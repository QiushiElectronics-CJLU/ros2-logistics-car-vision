# Purpose: verify debug prints reachable URLs only after HTTP bind succeeds.
from contextlib import redirect_stdout
import io
import json
import subprocess
import unittest
from unittest.mock import Mock, patch
from car26.hmi.module import HmiModule, preview_urls
from car26.telemetry import Telemetry


class PreviewUrlTests(unittest.TestCase):
    # ***
    # 函数名字：test_wildcard_uses_current_addresses_and_deduplicates
    # 函数作用：验证通配监听使用当前网卡地址，忽略回环并去重，不硬编码板端IP。
    # 参数意义与范围：self：当前测试实例；网卡返回值为模拟数据。
    # ***
    def test_wildcard_uses_current_addresses_and_deduplicates(self):
        data = [{'addr_info': [{'family':'inet','scope':'host','local':'127.0.0.1'},
                              {'family':'inet','scope':'global','local':'192.168.137.20'},
                              {'family':'inet','scope':'global','local':'192.168.137.20'}]}]
        with patch('car26.hmi.module.subprocess.run', return_value=Mock(stdout=json.dumps(data))):
            self.assertEqual(preview_urls('0.0.0.0', 8081), ['http://192.168.137.20:8081/'])
        with patch('car26.hmi.module.subprocess.run', side_effect=FileNotFoundError):
            self.assertEqual(preview_urls('0.0.0.0', 8081), ['http://127.0.0.1:8081/'])
        self.assertEqual(preview_urls('127.0.0.1', 8082), ['http://127.0.0.1:8082/'])

    # ***
    # 函数名字：test_output_matches_live_listener_and_work_stays_quiet
    # 函数作用：用真实临时HTTP端口核对打印地址，确认work和关闭HMI时没有输出。
    # 参数意义与范围：self：当前测试实例；只监听回环地址，不打开相机或串口。
    # ***
    def test_output_matches_live_listener_and_work_stays_quiet(self):
        import http.client
        for mode, enabled in (('work', True), ('debug', False), ('debug', True)):
            hmi = HmiModule(dict(host='127.0.0.1',port=0,preview_fps=10,
                                max_stream_clients=1,enabled=enabled), Telemetry(), mode=mode)
            output = io.StringIO()
            try:
                with redirect_stdout(output):
                    hmi.start()
                if mode == 'debug' and enabled:
                    url = f'http://127.0.0.1:{hmi.server.server_port}/'
                    self.assertIn('Web 预览地址：'+url, output.getvalue())
                    conn = http.client.HTTPConnection('127.0.0.1', hmi.server.server_port, timeout=2)
                    try:
                        conn.request('GET', '/api/status')
                        status = json.loads(conn.getresponse().read())
                    finally:
                        conn.close()
                    self.assertEqual(status['hmi']['preview_urls'], [url])
                else:
                    self.assertEqual(output.getvalue(), '')
            finally:
                hmi.close()

    # ***
    # 函数名字：test_bind_failure_does_not_print_ready_url
    # 函数作用：确认端口绑定失败时不会误报可访问地址。
    # 参数意义与范围：self：当前测试实例；HTTP服务器构造失败由模拟异常触发。
    # ***
    def test_bind_failure_does_not_print_ready_url(self):
        hmi = HmiModule(dict(host='127.0.0.1',port=8080,preview_fps=10,
                            max_stream_clients=1), Telemetry(), mode='debug')
        output = io.StringIO()
        with patch('car26.hmi.module.ThreadingHTTPServer', side_effect=OSError('busy')), redirect_stdout(output):
            with self.assertRaises(OSError):
                hmi.start()
        self.assertEqual(output.getvalue(), '')


if __name__ == '__main__':
    unittest.main()
