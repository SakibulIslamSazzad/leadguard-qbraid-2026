"""One externally monitored worker. Caller supplies request_path and optional test caps."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import psutil

request_path = Path(request_path).resolve()
request = json.loads(request_path.read_text())
root = Path(__file__).resolve().parent
output = Path(request["output"])
output.mkdir(parents=True, exist_ok=True)
status_path = output / "supervisor.json"
assert not status_path.exists(), "Preserve supervised job outcome"
wall_limit = globals().get("wall_limit", 300)
memory_limit = globals().get("memory_limit", 8 * 1024 ** 3)
worker_path = globals().get("worker_path", root / "zx_worker.py")
environment = dict(os.environ)
for key in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "RAYON_NUM_THREADS", "QISKIT_NUM_PROCS"]:
    environment[key] = "1"
environment["QISKIT_PARALLEL"] = "FALSE"
environment["PYTHONIOENCODING"] = "utf-8"
started = time.perf_counter()
peak_rss = 0
status = "running"
with (output / "worker.log").open("w", encoding="utf-8") as stream:
    process = subprocess.Popen([sys.executable, str(worker_path), "--request", str(request_path)], stdout=stream, stderr=subprocess.STDOUT, env=environment, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    while process.poll() is None:
        try:
            parent = psutil.Process(process.pid)
            descendants = parent.children(recursive=True)
            rss = parent.memory_info().rss
            for child in descendants:
                try:
                    rss += child.memory_info().rss
                except psutil.NoSuchProcess:
                    pass
            peak_rss = max(peak_rss, rss)
        except psutil.NoSuchProcess:
            descendants = []
        if time.perf_counter() - started > wall_limit:
            status = "timeout"
        elif peak_rss > memory_limit:
            status = "memory_limit"
        if status != "running":
            for child in descendants:
                try:
                    child.kill()
                except psutil.NoSuchProcess:
                    pass
            process.kill()
            process.wait()
            break
        time.sleep(0.05)
    process.wait()
if status == "running":
    status = "ok" if process.returncode == 0 and (output / "result.json").exists() else "worker_error"
outcome = {"status": status, "seconds": time.perf_counter() - started, "peak_tree_rss_sampled_bytes": peak_rss, "memory_measure": "sum of process-tree RSS polled every50ms; shared pages may double-count; transient peaks between polls are not observed; not an OS hard allocation cap", "wall_limit_seconds": wall_limit, "memory_limit_bytes": memory_limit, "returncode": process.returncode}
status_path.write_text(json.dumps(outcome, indent=2))
