# Purpose: verify project-scoped startup replacement and unrelated-process protection on Linux.
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
if sys.platform.startswith('linux'):
    spec = importlib.util.spec_from_file_location('start_guard', ROOT/'scripts/start_guard.py')
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)


@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux /proc and pidfd required')
class StartGuardTests(unittest.TestCase):
    # ***
    # 函数名字：test_ownership_boundaries
    # 函数作用：确认真实项目入口及ROS包装可识别，而引用脚本路径的工具和其它项目不被误选。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_ownership_boundaries(self):
        root = Path('/project/car26')
        cases = [(['python3', '-B', '-m', 'car26', '--config', str(root/'config/board.json')], root, True),
                 (['python3', '-m', 'car26', '--config', '/other/config.json'], root, False),
                 (['python3', '-c', 'import time; time.sleep(1)', str(root/'start.sh')], root, False),
                 (['cat', str(root/'start.sh')], root, False),
                 (['python3', str(root/'scripts/disc_preview.py')], Path('/'), True),
                 (['ros2', 'launch', 'car26_system', 'car26.launch.py'], root, True),
                 (['python3', '-m', 'car26'], Path('/project/car260'), False)]
        for args, cwd, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(guard.owned({'args': args, 'cwd': cwd}, root), expected)

    # ***
    # 函数名字：test_lock_waits_for_delayed_release
    # 函数作用：验证旧描述符稍晚释放时可等待完成，而不在退出交接瞬间失败。
    # 参数意义与范围：self：当前测试实例；仅锁定隔离测试文件。
    # ***
    def test_lock_waits_for_delayed_release(self):
        import threading
        parent = ROOT/'artifacts/start_guard_tests'
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as directory:
            path = Path(directory)/'runtime.lock'
            with path.open('a+') as old, path.open('a+') as new:
                guard.fcntl.flock(old, guard.fcntl.LOCK_EX | guard.fcntl.LOCK_NB)
                timer = threading.Timer(.25, old.close)
                timer.start()
                try:
                    guard.acquire_lock(new, 2, 'TEST_TIMEOUT')
                finally:
                    timer.join()

    # ***
    # 函数名字：test_replacement_stops_process_tree_and_preserves_unrelated
    # 函数作用：在隔离假项目中真实启动两次，确认旧主进程及子进程退出且无关进程存活。
    # 参数意义与范围：self：当前测试实例；不打开相机、不停止真实项目服务。
    # ***
    def test_replacement_stops_process_tree_and_preserves_unrelated(self):
        parent = ROOT/'artifacts/start_guard_tests'
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as directory:
            root = Path(directory)
            (root/'scripts').mkdir()
            shutil.copy2(ROOT/'scripts/start_guard.py', root/'scripts/start_guard.py')
            (root/'car26.py').write_text('''import json, os, subprocess, sys, time
from pathlib import Path
if '--check-files' in sys.argv: raise SystemExit(0)
child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(300)'])
Path('running.json').write_text(json.dumps({'pid':os.getpid(), 'child':child.pid}))
time.sleep(300)
''')
            unrelated = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(300)',
                                          str(root/'start.sh')], cwd=root)
            launched = []
            identities = {}
            try:
                command = [sys.executable, '-B', str(root/'scripts/start_guard.py'), '--mode', 'work',
                           '--', sys.executable, '-B', '-m', 'car26']
                for attempt in range(2):
                    marker = root/'running.json'
                    marker.unlink(missing_ok=True)
                    launched.append(subprocess.Popen(command, cwd=root, stdout=subprocess.DEVNULL,
                                                       stderr=subprocess.PIPE))
                    deadline = time.monotonic()+20
                    while not marker.exists():
                        if launched[-1].poll() is not None:
                            self.fail(launched[-1].stderr.read().decode())
                        self.assertLess(time.monotonic(), deadline, 'runtime startup timed out')
                        time.sleep(.05)
                    current = json.loads(marker.read_text())
                    if attempt == 0:
                        old = current
                        identities = {pid: guard.process(pid)['start'] for pid in current.values()}
                    else:
                        launched[0].wait(timeout=3)
                        for pid in old.values():
                            self.assertIsNone(guard.process(pid))
                    self.assertIsNone(unrelated.poll())
                self.assertIn('STARTUP_CLEANUP_OK', (root/'log/startup/cleanup.log').read_text())
            finally:
                for entry in [*launched, unrelated]:
                    if entry.poll() is None:
                        entry.terminate()
                    entry.wait(timeout=5)
                    if entry.stderr:
                        entry.stderr.close()
                for child in [*identities, locals().get('current', {}).get('child')]:
                    if child:
                        try: os.kill(child, 15)
                        except ProcessLookupError: pass


if __name__ == '__main__':
    unittest.main()
