# Purpose: stop only this project's previous runtimes and serialize startup before exec.
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


# ***
# 函数名字：process
# 函数作用：读取进程身份、父进程、命令及工作目录，忽略已退出或僵尸进程。
# 参数意义与范围：pid：正整数Linux进程号。
# ***
def process(pid):
    try:
        base = Path('/proc')/str(pid)
        fields = (base/'stat').read_text().rsplit(')', 1)[1].split()
        if fields[0] == 'Z':
            return None
        args = (base/'cmdline').read_bytes().decode(errors='replace').strip('\0').split('\0')
        return {'pid': pid, 'ppid': int(fields[1]), 'start': fields[19],
                'args': args, 'cwd': (base/'cwd').resolve(strict=True)}
    except (FileNotFoundError, ProcessLookupError):
        return None


# ***
# 函数名字：within
# 函数作用：按路径边界判断候选路径是否位于本项目内。
# 参数意义与范围：path：候选Path；root：项目根目录Path。
# ***
def within(path, root):
    return path == root or root in path.parents


# ***
# 函数名字：owned
# 函数作用：通过真实执行入口及配置路径识别项目运行进程，不匹配任意命令中的项目字符串。
# 参数意义与范围：item：process返回的进程字典；root：项目根目录绝对Path。
# ***
def owned(item, root):
    args, cwd = item['args'], item['cwd']
    if not args:
        return False
    executable = Path(args[0]).name
    script = (cwd/args[0]).resolve()
    module = None
    if executable.startswith('python') or executable in ('bash', 'sh'):
        index = 1
        while index < len(args) and args[index].startswith('-'):
            if args[index] == '-c':
                return False
            if args[index] == '-m':
                module = args[index+1] if index+1 < len(args) else None
                break
            index += 2 if args[index] in ('-X', '-W') else 1
        if module is None:
            if index >= len(args):
                return False
            script = (cwd/args[index]).resolve()
    config = None
    if '--config' in args:
        index = args.index('--config')+1
        if index < len(args):
            config = (cwd/args[index]).resolve()
    scoped = within(config, root) if config is not None else within(cwd, root)
    if module is not None:
        return module == 'car26' and scoped
    if within(script, root/'install') and '/lib/' in str(script):
        return True
    entries = {'start.sh', 'start_coloritems.sh', 'start_qr_test.sh', 'start_disc_test.sh',
               'disc_preview.py', 'qr_preview_entry.py', 'qr_preview_20261118.py', 'entrypoint.py'}
    if script.name in entries and within(script, root):
        return True
    return script.name == 'ros2' and 'launch' in args and 'car26_system' in args and scoped


# ***
# 函数名字：protected_pids
# 函数作用：保护启动协调器自身及调用链上的终端、SSH和父进程。
# 参数意义与范围：无。
# ***
def protected_pids():
    result = set()
    pid = os.getpid()
    while pid > 0 and pid not in result:
        result.add(pid)
        item = process(pid)
        if item is None:
            break
        pid = item['ppid']
    return result


# ***
# 函数名字：targets
# 函数作用：找出本项目旧运行进程及其全部后代，包括失去原父进程的已记录子节点。
# 参数意义与范围：root：项目根目录；protected：受保护PID集合；known：此前观察到的PID到启动时间映射。
# ***
def targets(root, protected, known):
    items = {}
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            item = process(int(entry.name))
            if item:
                items[item['pid']] = item
    selected = {pid: item for pid, item in items.items() if pid not in protected and
                (owned(item, root) or known.get(pid) == item['start'])}
    changed = True
    while changed:
        changed = False
        for pid, item in items.items():
            if pid not in protected and pid not in selected and item['ppid'] in selected:
                selected[pid] = item
                changed = True
    return selected


# ***
# 函数名字：send
# 函数作用：利用pidfd及启动时间核对向指定旧进程发送信号，避免误伤复用的PID。
# 参数意义与范围：item：目标进程身份字典；number：SIGTERM或SIGKILL。
# ***
def send(item, number):
    try:
        fd = os.pidfd_open(item['pid'])
        try:
            current = process(item['pid'])
            if current and current['start'] == item['start']:
                signal.pidfd_send_signal(fd, number)
        finally:
            os.close(fd)
    except ProcessLookupError:
        pass


# ***
# 函数名字：stop_services
# 函数作用：停止ExecStart指向本项目的其它服务，并通过真实cgroup跳过自身所属服务。
# 参数意义与范围：root：项目根目录；log：接受一条字符串的日志回调。
# ***
def stop_services(root, log):
    if not Path('/run/systemd/system').exists():
        return
    cgroup = Path('/proc/self/cgroup').read_text()
    listing = subprocess.run(['systemctl', 'list-units', '--type=service', '--all', '--plain',
                              '--no-legend', '--no-pager'], check=True, capture_output=True, text=True)
    for line in listing.stdout.splitlines():
        unit = line.split()[0]
        if not unit.endswith('.service'):
            continue
        if any(unit in row.split(':', 2)[-1].strip().split('/') for row in cgroup.splitlines()):
            continue
        command = subprocess.run(['systemctl', 'show', unit, '--property=ExecStart', '--value'],
                                 check=True, capture_output=True, text=True).stdout
        if str(root)+'/' not in command:
            continue
        log('systemctl stop '+unit)
        subprocess.run(['systemctl', 'stop', unit], check=True, capture_output=True, text=True, timeout=30)


# ***
# 函数名字：stop_processes
# 函数作用：先温和停止项目运行树，最多等待12秒，再强制清理并确认不再残留。
# 参数意义与范围：root：项目根目录；protected：受保护PID集合；known：既有所有者身份映射；log：日志回调。
# ***
def stop_processes(root, protected, known, log):
    signalled = set()
    for number, seconds in ((signal.SIGTERM, 12), (signal.SIGKILL, 3)):
        deadline = time.monotonic()+seconds
        while True:
            remaining = targets(root, protected, known)
            if not remaining:
                return
            known.update({pid: item['start'] for pid, item in remaining.items()})
            for pid, item in remaining.items():
                identity = (pid, item['start'], number)
                if identity not in signalled:
                    log(f'{signal.Signals(number).name} pid={pid} argv={item["args"]!r}')
                    send(item, number)
                    signalled.add(identity)
            if time.monotonic() >= deadline:
                break
            time.sleep(.1)
    raise RuntimeError('STARTUP_CLEANUP_FAILED: project processes remain')


# ***
# 函数名字：acquire_lock
# 函数作用：有界等待旧进程最后的文件描述符释放，避免退出瞬间误判为互斥冲突。
# 参数意义与范围：handle：已打开的锁文件；seconds：正数超时秒数；error：超时错误字符串。
# ***
def acquire_lock(handle, seconds, error):
    deadline = time.monotonic()+seconds
    while True:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            if time.monotonic() >= deadline:
                raise RuntimeError(error)
            time.sleep(.1)


# ***
# 函数名字：main
# 函数作用：预检启动命令，串行交接项目服务和运行进程，持有互斥锁后直接执行新应用。
# 参数意义与范围：无；命令行接受--mode work/debug及--后的已解析应用参数列表。
# ***
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=('work', 'debug'), required=True)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        parser.error('missing runtime command')
    root = Path(__file__).resolve().parent.parent
    os.chdir(root)
    directory = root/'log/startup'
    directory.mkdir(parents=True, exist_ok=True)
    output = (directory/'cleanup.log').open('a', encoding='utf-8', buffering=1)

    # ***
    # 函数名字：log
    # 函数作用：记录启动清理动作，debug同时显示，work只写文件。
    # 参数意义与范围：message：一条清理诊断字符串。
    # ***
    def log(message):
        print(message, file=output, flush=True)
        if args.mode == 'debug':
            print(message, flush=True)

    preflight = '--check-files' if '-m' in command else '--check'
    result = subprocess.run([*command, preflight], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError('STARTUP_PREFLIGHT_FAILED: '+result.stdout+result.stderr)
    gate = (directory/'startup.lock').open('a+')
    acquire_lock(gate, 35, 'STARTUP_LOCK_TIMEOUT')
    with gate:
        protected = protected_pids()
        known = {}
        owner = directory/'owner.json'
        if owner.exists():
            previous = json.loads(owner.read_text())
            known[previous['pid']] = previous['start']
        # Collect descendants before stopping their supervising service.
        known.update({pid: item['start'] for pid, item in targets(root, protected, known).items()})
        stop_services(root, log)
        stop_processes(root, protected, known, log)
        runtime = (directory/'runtime.lock').open('a+')
        acquire_lock(runtime, 10, 'RUNTIME_RELEASE_TIMEOUT')
        os.set_inheritable(runtime.fileno(), True)
        identity = process(os.getpid())
        temporary = owner.with_suffix('.new')
        temporary.write_text(json.dumps({'pid': identity['pid'], 'start': identity['start']}))
        os.replace(temporary, owner)
        log('STARTUP_CLEANUP_OK: exec '+repr(command))
    output.close()
    os.execvp(command[0], command)


if __name__ == '__main__':
    main()
