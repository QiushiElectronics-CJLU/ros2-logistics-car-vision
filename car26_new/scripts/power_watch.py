# Purpose: correlate read-only RDK voltage, USB, service and camera observations over SSH.
import argparse
import csv
import datetime
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request


# ***
# 函数名字：read_text
# 函数作用：读取可选系统节点；节点消失或权限不足时保留空值而不推测读数。
# 参数意义与范围：path：Path对象或路径字符串；指向只读系统节点。
# ***
def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return None


# ***
# 函数名字：read_sensors
# 函数作用：采集hwmon测量值及告警，保留通道身份，不把内部电压解释为输入5V。
# 参数意义与范围：root：hwmon目录Path；默认Linux系统目录，测试可使用临时目录。
# ***
def read_sensors(root=Path("/sys/class/hwmon")):
    result = []
    for device in sorted(root.glob("hwmon*")):
        driver = read_text(device / "name") or device.name
        for pattern, unit, scale in [("in*_input", "V", 1000), ("temp*_input", "C", 1000),
                                     ("curr*_input", "A", 1000), ("power*_input", "W", 1000000),
                                     ("*_alarm", "flag", 1)]:
            for path in sorted(device.glob(pattern)):
                raw = read_text(path)
                try:
                    value = float(raw) / scale
                    if not math.isfinite(value):
                        continue
                except (ValueError, TypeError):
                    continue
                channel = path.name.rsplit("_", 1)[0]
                result.append({"path": str(path), "driver": driver,
                               "label": read_text(device / (channel + "_label")) or channel,
                               "value": value, "unit": unit,
                               "rail": "soc_internal" if driver == "pvt" and unit == "V" else "unverified"})
    return result


# ***
# 函数名字：usb_snapshot
# 函数作用：通过设备链接与sysfs记录相机是否存在、所在USB端口及休眠状态，不打开视频设备。
# 参数意义与范围：无。
# ***
def usb_snapshot():
    result = []
    for link in sorted(Path("/dev/v4l/by-id").glob("*video-index0")):
        video = link.resolve()
        interface = Path("/sys/class/video4linux") / video.name / "device"
        parent = interface.resolve()
        while parent != parent.parent and not (parent / "idVendor").exists():
            parent = parent.parent
        result.append({"id": link.name, "present": video.exists(), "video": str(video),
                       "port": parent.name, "product": read_text(parent / "product"),
                       "runtime_status": read_text(parent / "power/runtime_status"),
                       "power_control": read_text(parent / "power/control"),
                       "speed_mbps": read_text(parent / "speed")})
    return result


# ***
# 函数名字：classify_kernel
# 函数作用：给相关内核日志标注事件类型；USB断连本身不作为欠压结论。
# 参数意义与范围：message：内核日志原文字符串。
# ***
def classify_kernel(message):
    text = message.lower()
    if any(word in text for word in ["over-current", "overcurrent"]):
        return "overcurrent_reported"
    if any(word in text for word in ["under-voltage", "undervoltage", "brownout"]):
        return "undervoltage_reported"
    if "usb disconnect" in text:
        return "usb_disconnect"
    if any(word in text for word in ["new high-speed usb", "new full-speed usb", "new superspeed usb"]):
        return "usb_connect"
    if "usb" in text and any(word in text for word in ["error", "not responding", "not accepting", "unable to enumerate", "failed"]):
        return "usb_error"
    if "uvcvideo" in text and "failed" in text:
        return "uvc_error"
    if any(word in text for word in ["out of memory", "oom-kill", "thermal shutdown"]):
        return "system_error"
    return None


# ***
# 函数名字：kernel_events
# 函数作用：按journal游标增量读取内核事件，同时标注历史记录、日志不可用及追赶截断。
# 参数意义与范围：cursor：上一轮journal游标字符串或None；None读取最多20条历史内核记录。
# ***
def kernel_events(cursor):
    command = ["journalctl", "-k", "-b", "0", "--no-pager", "-o", "json", "--show-cursor"]
    command += ["--after-cursor=" + cursor, "-n", "200"] if cursor else ["-n", "20"]
    try:
        run = subprocess.run(command, capture_output=True, text=True, timeout=1)
    except (OSError, subprocess.TimeoutExpired) as error:
        return cursor, [], str(error)
    if run.returncode:
        return cursor, [], run.stderr.strip()
    events, count, next_cursor = [], 0, cursor
    for line in run.stdout.splitlines():
        if line.startswith("-- cursor: "):
            next_cursor = line[len("-- cursor: "):]
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        count += 1
        next_cursor = row.get("__CURSOR", next_cursor)
        message = row.get("MESSAGE", "")
        if not isinstance(message, str):
            continue
        kind = classify_kernel(message)
        if kind:
            events.append({"kind": kind, "message": message, "history": cursor is None,
                           "wall_us": row.get("__REALTIME_TIMESTAMP"),
                           "monotonic_us": row.get("__MONOTONIC_TIMESTAMP"),
                           "boot_id": row.get("_BOOT_ID")})
    return next_cursor, events, "journal_batch_may_be_truncated" if cursor and count >= 200 else None


# ***
# 函数名字：service_snapshot
# 函数作用：读取既有视觉服务状态，不启动、停止或重启服务。
# 参数意义与范围：无。
# ***
def service_snapshot():
    command = ["systemctl", "show", "car26-object.service", "-p", "ActiveState", "-p", "SubState",
               "-p", "MainPID", "-p", "NRestarts"]
    try:
        run = subprocess.run(command, capture_output=True, text=True, timeout=1)
        return dict(line.split("=", 1) for line in run.stdout.splitlines() if "=" in line) if run.returncode == 0 else {"error": run.stderr.strip()}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"error": str(error)}


# ***
# 函数名字：collect
# 函数作用：在板端前台有界采样，并仅向SSH标准输出发送JSON，不写板端文件或更改设备。
# 参数意义与范围：args：已校验命令行参数，duration为1～86400秒，interval为0.5～60秒。
# ***
def collect(args):
    start, cursor = time.monotonic(), None
    # Loopback requests bypass any inherited HTTP proxy.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    sequence = 0
    while time.monotonic() - start < args.duration:
        begin = time.monotonic()
        sample = {"kind": "sample", "schema": 1, "index": sequence,
                  "time": datetime.datetime.now().astimezone().isoformat(),
                  "monotonic_s": begin, "boot_id": read_text("/proc/sys/kernel/random/boot_id"),
                  "input_5v_measurement": {"available": False, "reason": "no_verified_input_or_USB_5V_sensor"},
                  "sensors": read_sensors(), "usb": usb_snapshot(), "service": service_snapshot()}
        try:
            with opener.open("http://127.0.0.1:8080/api/status", timeout=0.6) as response:
                status = json.load(response)
            camera = status.get("camera", {})
            sample["camera"] = {key: camera.get(key) for key in ["state", "role", "sequence", "frame_timestamp", "capture_fps", "processing_ms", "error"]}
            stamp = camera.get("frame_timestamp")
            sample["camera"]["age_s"] = max(0, time.monotonic() - stamp) if isinstance(stamp, (int, float)) else None
        except (OSError, ValueError) as error:
            sample["camera"] = {"error": str(error), "state": "http_unavailable"}
        cursor, sample["events"], sample["journal_error"] = kernel_events(cursor)
        sample["collection_ms"] = round((time.monotonic() - begin) * 1000, 2)
        print(json.dumps(sample, ensure_ascii=True), flush=True)
        sequence += 1
        time.sleep(max(0, min(args.interval - (time.monotonic() - begin), args.duration - (time.monotonic() - start))))


# ***
# 函数名字：write_summary
# 函数作用：生成可追溯汇总，保留每个电压通道的极值且不据内部电压判断USB供电正常。
# 参数意义与范围：directory：本地输出目录Path；samples：当前采样记录列表；complete：远程采集是否正常完成。
# ***
def write_summary(directory, samples, complete):
    channels, counts, events = {}, {}, []
    for sample in samples:
        for sensor in sample["sensors"]:
            key = sensor["path"]
            item = channels.setdefault(key, {**sensor, "minimum": sensor["value"], "maximum": sensor["value"]})
            item["minimum"] = min(item["minimum"], sensor["value"])
            item["maximum"] = max(item["maximum"], sensor["value"])
        for event in sample["events"]:
            events.append(event)
            if not event["history"]:
                counts[event["kind"]] = counts.get(event["kind"], 0) + 1
    result = {"complete": complete, "samples": len(samples), "input_5v_measured": False,
              "conclusion": "Cannot confirm or exclude input/USB power faults; no verified 5V telemetry. Short voltage dips can be missed by periodic sampling.",
              "start": samples[0]["time"] if samples else None,
              "end": samples[-1]["time"] if samples else None,
              "observed_event_counts": counts, "journal_errors": sum(bool(s.get("journal_error")) for s in samples),
              "channels": list(channels.values()), "events": events}
    (directory / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    with (directory / "sensors.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(["time", "monotonic_s", "driver", "label", "value", "unit", "rail", "path"])
        for sample in samples:
            for sensor in sample["sensors"]:
                writer.writerow([sample["time"], sample["monotonic_s"], *[sensor[k] for k in ["driver", "label", "value", "unit", "rail", "path"]]])
    write_report(directory, samples, result)
    return result


# ***
# 函数名字：write_report
# 函数作用：生成无需联网的交互报告，按独立传感器通道画曲线并对照USB事件时间。
# 参数意义与范围：directory：本地输出目录Path；samples：采样列表；summary：write_summary汇总字典。
# ***
def write_report(directory, samples, summary):
    template = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>RDK 供电与USB监控记录</title>
<style>body{font:16px system-ui,sans-serif;max-width:1100px;margin:32px auto;padding:0 20px;color:#182533;background:#f3f6f8}h1{font-size:25px}.note{padding:16px;background:#fff1cf;border-left:5px solid #ad6900;line-height:1.7}.card{background:white;padding:20px;margin:18px 0;border-radius:10px}select{padding:8px;max-width:100%}svg{width:100%;height:auto}table{width:100%;border-collapse:collapse;font-size:13px}td,th{text-align:left;padding:10px;border-bottom:1px solid #ddd;overflow-wrap:anywhere}p{line-height:1.6}#hint{font-size:13px;color:#485969}.scroll{overflow:auto}code{font-size:13px}</style>
<h1>RDK 供电与 USB 监控记录</h1>
<div class="note"><b>未测量输入 5V 或 USB VBUS，不能确认或排除供电故障。</b><br>下方 PVT 电压属于 SoC 内部通道，不能代表相机端的 5V。周期采样也可能漏掉短时电压跌落；需要相机端外部电压测量才能进一步确认。</div>
<div class="card"><p id="stats"></p><p id="range"></p><p id="sampling"></p></div>
<div class="card"><label>选择内部传感器通道：<select id="channel"></select></label><p id="hint"></p><svg id="chart" viewBox="0 0 1000 290" role="img" aria-label="单通道读数与USB事件时间线"></svg></div>
<div class="card"><h2>USB 和供电相关内核事件</h2><p>红线标记本次观测到的USB断连；历史事件不会计入本轮故障次数。日志读取异常不代表系统无故障。</p><div class="scroll"><table><thead><tr><th>北京时间</th><th>范围</th><th>事件</th><th>日志原文</th></tr></thead><tbody id="events"></tbody></table></div></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const {samples,summary}=JSON.parse(document.getElementById('data').textContent);
// ***
// 函数名字：el
// 函数作用：获取报告元素。
// 参数意义与范围：id：报告内的元素ID字符串。
// ***
function el(id){return document.getElementById(id)}
// ***
// 函数名字：text
// 函数作用：安全显示文字，不执行日志内容。
// 参数意义与范围：id：报告元素ID；s：要显示的文字。
// ***
function text(id,s){el(id).textContent=s}
const drops=[];for(const e of summary.events){if(!e.history&&e.kind==='usb_disconnect')drops.push(e)}
text('stats',`采集${summary.complete?'完成':'未完整结束'} · ${samples.length}个样本 · 新USB断连${drops.length}次 · 日志读取告警${summary.journal_errors}次`);
text('range',`${summary.start||'无样本'} 至 ${summary.end||'无样本'}`);
const cameras=[],services=[];for(const s of samples){cameras.push(s.camera||{});services.push(s.service||{})}
text('sampling',`相机帧序号：${cameras[0]?.sequence??'未知'} → ${cameras.at(-1)?.sequence??'未知'}；服务重试计数：${services[0]?.NRestarts??'未知'} → ${services.at(-1)?.NRestarts??'未知'}。各样本有时间戳，连续增长只能说明这段时间内采集在推进。`);
const selector=el('channel');
for(const c of summary.channels){const o=document.createElement('option');o.value=c.path;o.textContent=`${c.driver} / ${c.label} (${c.unit})`;selector.append(o)}
const NS='http://www.w3.org/2000/svg';
// ***
// 函数名字：node
// 函数作用：创建SVG元素。
// 参数意义与范围：tag：SVG标签名；attributes：属性字典；value：可选文字。
// ***
function node(tag,attributes={},value){const n=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attributes))n.setAttribute(k,v);if(value!==undefined)n.textContent=value;el('chart').append(n);return n}
// ***
// 函数名字：plot
// 函数作用：绘制当前传感器通道和USB事件时间线。
// 参数意义与范围：无；读取当前下拉框及已采集数据。
// ***
function plot(){const svg=el('chart');svg.replaceChildren();let c;for(const entry of summary.channels){if(entry.path===selector.value)c=entry}if(!c)return;
const points=[];for(const s of samples){for(const v of s.sensors){if(v.path===c.path)points.push([s.monotonic_s,v.value,s.time])}}if(!points.length)return;
const t0=samples[0].monotonic_s,t1=samples.at(-1).monotonic_s,lo=c.minimum,hi=c.maximum,pad=Math.max((hi-lo)*.15,.002);
// ***
// 函数名字：x
// 函数作用：将单调时间转为横坐标。
// 参数意义与范围：t：采样单调时间，非负秒值。
// ***
function x(t){return 70+(t-t0)/Math.max(t1-t0,.001)*890}
// ***
// 函数名字：y
// 函数作用：将当前通道数值转为纵坐标。
// 参数意义与范围：v：当前通道有限测量值。
// ***
function y(v){return 240-(v-(lo-pad))/(hi-lo+2*pad)*210}
text('hint',`${c.path}；最小 ${lo.toFixed(4)} ${c.unit}，最大 ${hi.toFixed(4)} ${c.unit}。曲线纵轴自动缩放，波动不等于欠压。`);
node('line',{x1:70,y1:240,x2:960,y2:240,stroke:'#8093a4'});node('line',{x1:70,y1:30,x2:70,y2:240,stroke:'#8093a4'});
node('text',{x:5,y:35,'font-size':12},`${(hi+pad).toFixed(3)} ${c.unit}`);node('text',{x:5,y:240,'font-size':12},`${(lo-pad).toFixed(3)} ${c.unit}`);
node('text',{x:70,y:270,'font-size':12},'0秒');node('text',{x:885,y:270,'font-size':12},`${(t1-t0).toFixed(1)}秒`);
for(const e of drops){const t=Number(e.monotonic_us)/1e6;if(t>=t0&&t<=t1)node('line',{x1:x(t),y1:30,x2:x(t),y2:240,stroke:'#d33','stroke-dasharray':'4 3'})}
const coordinates=[];for(const p of points)coordinates.push(`${x(p[0])},${y(p[1])}`);
node('polyline',{points:coordinates.join(' '),fill:'none',stroke:'#176a98','stroke-width':2});
for(const p of points){const dot=node('circle',{cx:x(p[0]),cy:y(p[1]),r:3,fill:'#176a98'});const title=document.createElementNS(NS,'title');title.textContent=`${p[2]}: ${p[1]} ${c.unit}`;dot.append(title)}}
selector.addEventListener('change',plot);plot();
for(const e of summary.events){const tr=document.createElement('tr');const at=e.wall_us?new Date(Number(e.wall_us)/1000).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false}):'未知';for(const v of [at,e.history?'启动前历史':'本次监控',e.kind,e.message]){const td=document.createElement('td');td.textContent=v;tr.append(td)}el('events').append(tr)}
if(!summary.events.length){const tr=document.createElement('tr');const td=document.createElement('td');td.colSpan=4;td.textContent='未记录到匹配的内核事件；这不证明供电正常。';tr.append(td);el('events').append(tr)}
</script></html>"""
    payload = json.dumps({"samples": samples, "summary": summary}, ensure_ascii=True).replace("<", "\\u003c")
    (directory / "report.html").write_text(template.replace("__DATA__", payload), encoding="utf-8")


# ***
# 函数名字：watch
# 函数作用：从Windows通过SSH执行只读采集，实时显示状态，将完整样本和错误保存于本项目。
# 参数意义与范围：args：已校验参数；host为SSH目标，output为本项目内目录或None。
# ***
def watch(args):
    root = Path(__file__).resolve().parent.parent
    directory = Path(args.output).resolve() if args.output else root / "artifacts/power_watch" / datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    if not directory.is_relative_to(root):
        raise ValueError("OUTPUT_MUST_STAY_IN_THIS_PROJECT")
    directory.mkdir(parents=True, exist_ok=False)
    command = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6", "-o", "ServerAliveInterval=5",
               "-o", "ServerAliveCountMax=2", args.host, "python3", "-B", "-u", "-", "--collect",
               "--duration", str(args.duration), "--interval", str(args.interval)]
    samples, completed = [], False
    print("OUTPUT", directory, flush=True)
    print("5V input / USB VBUS measurement: unavailable; PVT values are internal SoC readings.", flush=True)
    with (directory / "ssh.stderr.log").open("w", encoding="utf-8") as errors, (directory / "samples.jsonl").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors, text=True, encoding="utf-8")
        try:
            process.stdin.write(Path(__file__).read_text(encoding="utf-8"))
            process.stdin.close()
            for line in process.stdout:
                sample = json.loads(line)
                samples.append(sample)
                log.write(json.dumps(sample, ensure_ascii=False) + "\n")
                log.flush()
                camera, service = sample["camera"], sample["service"]
                ports = ",".join(s["port"] for s in sample["usb"]) or "none"
                voltage = next((s for s in sample["sensors"] if s["unit"] == "V" and s["driver"] == "pvt"), None)
                voltage_text = f"PVT[{voltage['label']}]={voltage['value']:.3f}V" if voltage else "PVT=unavailable"
                print(sample["time"], "USB=" + ports, "camera=" + str(camera.get("state")),
                      "frame=" + str(camera.get("sequence")), "restarts=" + str(service.get("NRestarts")),
                      voltage_text, "events=" + str(len(sample["events"])), "poll_ms=" + str(sample["collection_ms"]), flush=True)
                for event in sample["events"]:
                    print("HISTORY" if event["history"] else "EVENT", event["kind"], event["message"], flush=True)
                if sample["journal_error"]:
                    print("JOURNAL_WARNING", sample["journal_error"], flush=True)
            completed = process.wait(timeout=10) == 0 and bool(samples)
        except KeyboardInterrupt:
            print("Stopped by user; retaining collected samples.", flush=True)
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            process.stdout.close()
            if not process.stdin.closed:
                process.stdin.close()
            result = write_summary(directory, samples, completed)
            print("SUMMARY", json.dumps({k: result[k] for k in ["complete", "samples", "observed_event_counts", "journal_errors", "input_5v_measured"]}), flush=True)
    return 0 if completed else 1


# ***
# 函数名字：main
# 函数作用：校验有界运行参数，选择本地SSH监控或板端只读采集模式。
# 参数意义与范围：无；参数来自命令行。
# ***
def main():
    parser = argparse.ArgumentParser(description="Read-only RDK power/USB correlation; no verified 5V sensor, no automatic power diagnosis.")
    parser.add_argument("--host", default="root@192.168.137.14")
    parser.add_argument("--duration", type=float, default=600)
    parser.add_argument("--interval", type=float, default=1)
    parser.add_argument("--output")
    parser.add_argument("--collect", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not math.isfinite(args.duration) or not 1 <= args.duration <= 86400:
        parser.error("duration must be 1..86400 seconds")
    if not math.isfinite(args.interval) or not 0.5 <= args.interval <= 60:
        parser.error("interval must be 0.5..60 seconds")
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@-]*", args.host):
        parser.error("host must be a simple SSH host or user@host")
    if args.collect:
        collect(args)
        return 0
    return watch(args)


if __name__ == "__main__":
    raise SystemExit(main())
