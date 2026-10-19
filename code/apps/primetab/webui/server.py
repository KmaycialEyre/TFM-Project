"""Local PrimeTab WebUI: serial GPU jobs and live per-batch progress."""
from __future__ import annotations

import argparse
import copy
import csv
import json
import mimetypes
import os
from pathlib import Path
import queue
import re
import signal
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from schema import MAX_BYTES, ROOT, DESIGN_DEFAULTS, design_input, preview, read_input

HERE = Path(__file__).resolve().parent
RESOURCE_FILES = ["models/tabpfn-v3-regressor-v3_default.ckpt", "data/tfm_features/source_scaled.npy",
                  "data/tfm_features/transformer.npz", "data/design_assets/source_labels.npy",
                  "data/design_assets/source_meta.parquet", "data/design_assets/floor_order.npy",
                  "data/design_assets/hela_scaled.npy", "data/design_assets/hela_meta.parquet",
                  "data/design_assets/hela_source_neighbors.npz"]


class Jobs:
    def __init__(self, args):
        self.args = args
        self.lock = threading.RLock()
        self.jobs = {}
        self.processes = {}
        self.queue = queue.Queue()
        args.work_dir.mkdir(parents=True, exist_ok=True)
        for saved in args.work_dir.glob("*/job.json"):
            try:
                job = json.loads(saved.read_text())
                if job["status"] in {"queued", "preparing", "running"}:
                    job.update(status="failed", error="服务已重启，请重新生成候选。", current=[])
                self.jobs[job["id"]] = job
            except (ValueError, KeyError):
                continue
        threading.Thread(target=self.loop, daemon=True).start()

    def ready(self):
        manifest = self.args.resources / "resource_manifest.json"
        if manifest.is_file():
            try:
                if json.loads(manifest.read_text()).get("ready_for_scoring") is not True:
                    return False
            except (OSError, ValueError):
                return False
        return all((self.args.resources / name).is_file() for name in RESOURCE_FILES)

    def save(self, job):
        path = self.args.work_dir / job["id"] / "job.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(job, ensure_ascii=False, allow_nan=False)+"\n")
        temp.replace(path)

    def snapshot(self, identity):
        with self.lock:
            job = copy.deepcopy(self.jobs[identity])
        if job["status"] in {"queued", "preparing", "running"} and job.get("started"):
            job["elapsed"] = time.time() - job["started"]
        return job

    def upload(self, data, filename):
        identity = str(uuid.uuid4())
        folder = self.args.work_dir / identity
        folder.mkdir(mode=0o700)
        path = folder / "input.csv"
        path.write_bytes(data)
        try:
            mode, frame = read_input(path)
        except Exception:
            path.unlink()
            folder.rmdir()
            raise
        job = {"id": identity, "filename": filename, "mode": mode, "input_count": len(frame),
               "total": len(frame) if mode == "features" else 0, "prepared": mode == "features",
               "done": 0, "status": "ready", "phase": "validating", "current": [],
               "rows": preview(frame, mode), "elapsed": 0, "cancel_requested": False}
        with self.lock:
            self.jobs[identity] = job
            self.save(job)
        return self.snapshot(identity)

    def start(self, identity):
        with self.lock:
            job = self.jobs[identity]
            if job["status"] not in {"ready", "generated"}:
                raise ValueError("这个任务已开始，请等待结果或创建新任务。")
            if not self.ready():
                raise ValueError("评分资源尚未配置。")
            job.update(status="queued", phase="queued", operation="score", started=time.time(), elapsed=0)
            self.save(job)
            self.queue.put(identity)
        return self.snapshot(identity)

    def design(self, payload):
        if not isinstance(payload, dict):
            raise ValueError("请填写一项编辑任务。")
        payload = dict(payload)
        auto_score = payload.pop("auto_score", False)
        if not isinstance(auto_score, bool):
            raise ValueError("自动评分参数需为布尔值。")
        design, data = design_input(payload)
        job = self.upload(data, design["name"])
        identity = job["id"]
        with self.lock:
            job = self.jobs[identity]
            job.update(design=design, auto_score=auto_score, rows=[], status="queued", phase="generating", operation="generate",
                       started=time.time())
            self.save(job)
            self.queue.put(identity)
        return self.snapshot(identity)

    def cancel(self, identity):
        with self.lock:
            job = self.jobs[identity]
            if job["status"] in {"queued", "preparing", "running"}:
                job.update(cancel_requested=True, status="cancelled", current=[], elapsed=time.time()-job["started"])
                self.save(job)
                process = self.processes.get(identity)
                if process:
                    self.terminate(process)
        return self.snapshot(identity)

    @staticmethod
    def terminate(process):
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
        def force():
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        threading.Thread(target=force, daemon=True).start()

    def loop(self):
        while True:
            identity = self.queue.get()
            try:
                self.execute(identity)
            except Exception:
                import traceback
                traceback.print_exc()
                with self.lock:
                    job = self.jobs[identity]
                    if job["status"] != "cancelled":
                        job.update(status="failed", error="任务启动失败，请查看服务日志。", current=[])
                        self.save(job)
            finally:
                self.queue.task_done()

    def execute(self, identity):
        folder = self.args.work_dir / identity
        with self.lock:
            job = self.jobs[identity]
            if job["status"] == "cancelled":
                return
            generating = job.get("operation") == "generate"
            job.update(status="preparing", phase="generating" if generating else "validating")
            env = os.environ.copy()
            env.update(PYTHONUNBUFFERED="1", OMP_NUM_THREADS="4", OPENBLAS_NUM_THREADS="4", MKL_NUM_THREADS="4",
                       TABPFN_DISABLE_TELEMETRY="1", HF_HUB_OFFLINE="1", DO_NOT_TRACK="1", TABPFN_MODEL_CACHE_DIR=str(self.args.resources / "models"))
            input_path = folder / ("candidates.csv" if job.get("design") and not generating else "input.csv")
            command = [sys.executable, str(HERE / "worker.py"), "--input", str(input_path),
                       "--output", str(folder), "--resources", str(self.args.resources),
                       "--device", self.args.device, "--pair-batch-size", str(self.args.pair_batch_size)]
            if generating:
                command.append("--generate-only")
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                       encoding="utf-8", errors="replace", env=env, cwd=ROOT, start_new_session=True)
            self.processes[identity] = process
        terminal_event = None
        with (folder / ("generation.log" if generating else "worker.log")).open("w") as log:
            for line in process.stdout:
                log.write(line)
                log.flush()
                if not line.startswith("WEBUI_EVENT "):
                    continue
                event = json.loads(line[len("WEBUI_EVENT "):])
                with self.lock:
                    if job["status"] == "cancelled":
                        continue
                    if event.get("status") in {"generated", "complete"}:
                        terminal_event = event
                        continue
                    for score in event.pop("scores", []):
                        job["rows"][score["index"]]["score"] = score["score"]
                    job.update(event)
                    job["elapsed"] = time.time() - job["started"]
                    self.save(job)
        code = process.wait()
        with self.lock:
            self.processes.pop(identity, None)
            if job["status"] != "cancelled":
                if code == 0 and terminal_event and terminal_event["status"] == ("generated" if generating else "complete"):
                    job.update(terminal_event)
                else:
                    job.update(status="failed", current=[], error=job.get("error", "任务执行中断，请重新生成候选。"))
            job["elapsed"] = time.time() - job["started"]
            if generating:
                job["generation_elapsed"] = job["elapsed"]
            self.save(job)
            if generating and job["status"] == "generated" and job.get("auto_score") and self.ready():
                self.start(identity)


class Handler(BaseHTTPRequestHandler):
    server_version = "PrimeTab/1"

    def log_message(self, fmt, *args):
        if self.command != "GET" or self.path == "/":
            super().log_message(fmt, *args)

    def send(self, data, status=200, mime="application/json; charset=utf-8", download=None):
        if isinstance(data, (dict, list)):
            data = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'")
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def file(self, path, download=None):
        self.send(path.read_bytes(), mime=mimetypes.guess_type(path.name)[0] or "application/octet-stream", download=download)

    def do_GET(self):
        path = urlsplit(self.path).path
        try:
            if path == "/api/health":
                return self.send({"ready": self.server.jobs.ready(), "model": "prism", "cell_line": "HeLa"})
            if path == "/api/example":
                return self.file(HERE / "examples/primetab-example.csv", "primetab-example.csv")
            if path == "/api/design-example":
                with (HERE / "examples/edit-task-example.csv").open() as handle:
                    row = next(csv.DictReader(handle))
                return self.send({"name": "示例编辑", **{key: row[key] for key in ("editseq", *DESIGN_DEFAULTS)}})
            match = re.fullmatch(r"/api/jobs/([a-f0-9-]{36})(/download|/candidates)?", path)
            if match:
                identity, download = match.groups()
                job = self.server.jobs.snapshot(identity)
                if download == "/candidates":
                    if not job.get("design") or not job.get("prepared"):
                        raise ValueError("候选生成后即可下载。")
                    return self.file(self.server.jobs.args.work_dir / identity / "candidates.csv", "primetab-candidates.csv")
                if download == "/download":
                    if job["status"] != "complete":
                        raise ValueError("评分完成后即可下载结果。")
                    return self.file(self.server.jobs.args.work_dir / identity / "results.csv", "primetab-results.csv")
                return self.send(job)
            static = {"/": "index.html", "/index.html": "index.html", "/app.js": "app.js", "/style.css": "style.css", "/favicon.svg": "favicon.svg"}
            if path in static:
                return self.file(HERE / "static" / static[path])
            self.send({"error": "未找到这个页面。"}, 404)
        except (KeyError, FileNotFoundError):
            self.send({"error": "未找到这个任务，请新建编辑任务。"}, 404)
        except ValueError as exc:
            self.send({"error": str(exc)}, 400)

    def do_POST(self):
        target = urlsplit(self.path)
        try:
            host = self.headers.get("Host", "")
            hostname = host.split(":")[0]
            if hostname not in {"localhost", "127.0.0.1"}:
                return self.send({"error": "请从本机地址访问。"}, 403)
            origin = self.headers.get("Origin")
            if origin and urlsplit(origin).netloc != host:
                return self.send({"error": "请求来源不匹配。"}, 403)
            if self.headers.get("Transfer-Encoding"):
                raise ValueError("不支持分块上传。")
            length = int(self.headers.get("Content-Length", 0))
            if length < 0 or length > MAX_BYTES:
                return self.send({"error": "输入内容需小于 10 MB。"}, 413)
            if target.path == "/api/designs":
                if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                    raise ValueError("请以 JSON 提交设计参数。")
                if not 0 < length <= 32 * 1024:
                    raise ValueError("设计参数不能为空，且需小于 32 KB。")
                self.connection.settimeout(30)
                data = self.rfile.read(length)
                if len(data) != length:
                    raise ValueError("设计参数提交不完整，请重试。")
                return self.send(self.server.jobs.design(json.loads(data)), 201)
            if target.path == "/api/uploads":
                name = Path(parse_qs(target.query).get("filename", ["input.csv"])[0]).name
                if not name.lower().endswith(".csv") or len(name) > 180:
                    raise ValueError("请选择名称不超过 180 字符的 CSV 文件。")
                if not length:
                    raise ValueError("CSV 不能为空。")
                self.connection.settimeout(30)
                data = self.rfile.read(length)
                if len(data) != length:
                    raise ValueError("CSV 上传不完整，请重试。")
                return self.send(self.server.jobs.upload(data, name), 201)
            match = re.fullmatch(r"/api/jobs/([a-f0-9-]{36})/(start|cancel)", target.path)
            if match:
                identity, action = match.groups()
                return self.send(getattr(self.server.jobs, action)(identity))
            self.send({"error": "未找到这个操作。"}, 404)
        except KeyError:
            self.send({"error": "未找到这个任务。"}, 404)
        except (ValueError, TimeoutError) as exc:
            self.send({"error": str(exc)}, 400)
        except Exception:
            import traceback
            traceback.print_exc()
            self.send({"error": "输入读取失败，请检查序列和设计参数。"}, 400)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--resources", type=Path, default=ROOT / "external_resources", help="Local model and reference data root")
    parser.add_argument("--work-dir", type=Path, default=ROOT / "outputs/webui")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--pair-batch-size", type=int, default=4)
    args = parser.parse_args()
    args.resources = args.resources.resolve()
    args.work_dir = args.work_dir.resolve()
    if args.pair_batch_size < 1:
        parser.error("pair-batch-size must be positive")
    jobs = Jobs(args)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.jobs = jobs
    print(f"PrimeTab: http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    finally:
        for process in list(jobs.processes.values()):
            jobs.terminate(process)
        server.server_close()


if __name__ == "__main__":
    main()
