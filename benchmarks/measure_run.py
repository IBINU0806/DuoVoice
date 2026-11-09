"""Run a command while capturing process-tree and host measurement evidence.

RSS is sampled (not an OS-recorded absolute peak). The Python socket guard is
only enforced inside the child interpreter and does not block native libraries
or child processes; it never proves physical network disconnection. CLI accepts
Python SCRIPT [ARGS...] or Python -c CODE [ARGS...], not other Python options.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import threading
import time

import psutil


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _safe_command(command):
    result = []
    redact_next = False
    for arg in command:
        if redact_next:
            result.append("<redacted>")
            redact_next = False
            continue
        result.append(re.sub(r"(?i)(token|api[-_]?key|password|secret)=.+", r"\1=<redacted>", arg))
        if re.search(r"(?i)^(--?(token|api[-_]?key|password|secret)|--.*(?:token|api[-_]?key|password|secret)|[A-Z0-9_]*(TOKEN|API_KEY|PASSWORD|SECRET))$", arg):
            redact_next = True
    return result


def _bootstrap(guard):
    guard_code = r'''\
import json, os, socket
_attempt_path = os.environ.get("DUOVOICE_NETWORK_ATTEMPTS")
_attempts = []
_original_connect = socket.socket.connect
_original_connect_ex = socket.socket.connect_ex
_original_sendto = socket.socket.sendto
def _deny(operation, address):
    try: destination = repr(address)[:256]
    except Exception: destination = "<unavailable>"
    _attempts.append({"operation": operation, "destination": destination})
    if _attempt_path:
        with open(_attempt_path, "w", encoding="utf-8") as f: json.dump(_attempts, f, indent=2)
    raise OSError("Python network access denied by measurement wrapper")
def _connect(self, address): return _deny("connect", address)
def _connect_ex(self, address): return _deny("connect_ex", address)
def _sendto(self, data, *args): return _deny("sendto", args[-1] if args else "<unknown>")
socket.socket.connect = _connect
socket.socket.connect_ex = _connect_ex
socket.socket.sendto = _sendto
if hasattr(socket.socket, "sendmsg"):
    socket.socket.sendmsg = lambda self, buffers, *args, **kwargs: _deny("sendmsg", args[0] if args else "<unknown>")
def _deny_name(operation, host): return _deny(operation, host)
socket.getaddrinfo = lambda host, *args, **kwargs: _deny_name("getaddrinfo", host)
socket.gethostbyname = lambda host: _deny_name("gethostbyname", host)
socket.gethostbyname_ex = lambda host: _deny_name("gethostbyname_ex", host)
'''
    prefix = "import runpy, sys\n"
    if guard:
        prefix += guard_code + "\n"
    return prefix + "script, *args = sys.argv[1:]\nif script == '-c':\n sys.argv = ['-c', *args[1:]]\n exec(compile(args[0], '<string>', 'exec'))\nelse:\n sys.argv = [script, *args]\n runpy.run_path(script, run_name='__main__')\n"


def _child_command(command, guard):
    if not command:
        raise ValueError("A command is required")
    is_python = Path(command[0]).name.lower().startswith("python") or Path(command[0]).resolve() == Path(sys.executable).resolve()
    if guard and not is_python:
        raise ValueError("--deny-python-network requires a Python command so the child socket guard can be installed")
    if is_python and len(command) > 1 and command[1].startswith("-") and command[1] != "-c":
        raise ValueError("Python commands support SCRIPT [ARGS...] or -c CODE [ARGS...]; other interpreter options are unsupported")
    if is_python and len(command) > 1 and command[1] == "-c" and len(command) < 3:
        raise ValueError("Python -c requires CODE")
    if is_python and len(command) < 2:
        raise ValueError("Python command requires SCRIPT or -c CODE")
    return [command[0], "-c", _bootstrap(guard), *command[1:]] if is_python else list(command)


def _source_hashes(script_path):
    hashes = {"command_script": {}, "runtime_modules": {}}
    if script_path and script_path.is_file():
        hashes["command_script"][str(script_path)] = sha256(script_path)
    project = Path(__file__).resolve().parents[1]
    for relative in ("pipeline.py", "config.py", "asr/whisper.py", "asr/phowhisper.py",
                     "nmt/nllb.py", "tts/cosyvoice.py", "audio/preprocess.py", "audio/aec.py", "audio/playback.py"):
        path = project / relative
        if path.is_file():
            hashes["runtime_modules"][relative] = sha256(path)
    return hashes


def _pump(pipe, path, destination):
    try:
        with open(path, "wb") as saved:
            while True:
                data = pipe.read1(4096)
                if not data:
                    break
                saved.write(data)
                saved.flush()
                destination.write(data)
                destination.flush()
    finally:
        pipe.close()


def parse_nvidia_memory(text, pids):
    values = []
    for row in csv.reader(text.splitlines()):
        try:
            if int(row[0].strip()) not in pids:
                continue
            value = float(row[1].strip())
            if not math.isfinite(value) or value < 0:
                return None
            values.append(int(value * 1024 * 1024))
        except (ValueError, IndexError):
            return None
    return sum(values) if values else None


def _sample_vram(process, stop, report, path):
    executable = shutil.which('nvidia-smi')
    if not executable:
        report['status'] = 'unavailable: nvidia-smi not found'
        return
    with path.open('x', encoding='utf-8') as stream:
        while not stop.is_set():
            try:
                pids = {p.pid for p in [process, *process.children(recursive=True)]}
                probe = subprocess.run([executable, '--query-compute-apps=pid,used_gpu_memory',
                                        '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=2)
                value = parse_nvidia_memory(probe.stdout, pids) if probe.returncode == 0 else None
                stream.write(json.dumps({'timestamp_utc': datetime.now(timezone.utc).isoformat(),
                                         'pids': sorted(pids), 'bytes': value,
                                         'raw_stdout': probe.stdout, 'raw_stderr': probe.stderr,
                                         'exit_code': probe.returncode}) + '\n'); stream.flush()
                report['attempts'] += 1
                if value is not None:
                    report['valid_samples'] += 1
                    report['peak_process_tree_bytes'] = max(report['peak_process_tree_bytes'] or 0, value)
                    report['status'] = 'sampled'
            except (OSError, psutil.NoSuchProcess, psutil.AccessDenied, subprocess.TimeoutExpired) as exc:
                report['last_error'] = type(exc).__name__ + ': ' + str(exc)
            stop.wait(1.0)


def run(command, output_dir, *, deny_python_network=False, sample_interval_s=0.1, sample_nvidia_vram=False):
    if not command:
        raise ValueError("A command is required")
    if sample_interval_s <= 0:
        raise ValueError("sample_interval_s must be positive")
    output_dir = Path(output_dir).resolve()
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory must be empty: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    stdout_path, stderr_path = output_dir / "stdout.log", output_dir / "stderr.log"
    attempts_path = output_dir / "network_attempts.json"
    started_utc = datetime.now(timezone.utc).isoformat()
    started = time.monotonic()
    script_path = Path(command[1]).resolve() if len(command) > 1 and Path(command[1]).is_file() else None
    source_before = _source_hashes(script_path)
    env = os.environ.copy()
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_DATASETS_OFFLINE="1",
               DUOVOICE_ALLOW_ONLINE_TTS="0")
    removed_credentials = sorted(key for key in env if re.search(r"TOKEN|API[_-]?KEY|PASSWORD|SECRET", key, re.I))
    for key in removed_credentials:
        env.pop(key, None)
    if deny_python_network:
        env["DUOVOICE_NETWORK_ATTEMPTS"] = str(attempts_path)
    child_command = _child_command(command, deny_python_network)
    child = subprocess.Popen(child_command, cwd=os.getcwd(), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out_thread = threading.Thread(target=_pump, args=(child.stdout, stdout_path, sys.stdout.buffer), daemon=True)
    err_thread = threading.Thread(target=_pump, args=(child.stderr, stderr_path, sys.stderr.buffer), daemon=True)
    out_thread.start(); err_thread.start()
    process = psutil.Process(child.pid)
    gpu_report = {'status': 'unavailable: no valid process memory sample', 'requested': sample_nvidia_vram,
                  'tool': 'nvidia-smi --query-compute-apps=pid,used_gpu_memory --format=csv,noheader,nounits',
                  'sample_interval_ms': 1000, 'attempts': 0, 'valid_samples': 0,
                  'peak_process_tree_bytes': None,
                  'caveat': 'Compute-process allocations only; WDDM or unsupported drivers may omit memory. Integrated/shared GPU memory not measured. Probe overhead may affect timing.'}
    gpu_stop = threading.Event()
    gpu_thread = None
    if sample_nvidia_vram:
        gpu_thread = threading.Thread(target=_sample_vram, args=(process, gpu_stop, gpu_report, output_dir / 'nvidia_vram.jsonl'), daemon=True)
        gpu_thread.start()
    peak_rss = None
    min_available = psutil.virtual_memory().available
    samples = 0
    while child.poll() is None:
        try:
            tree = [process, *process.children(recursive=True)]
            rss = sum(p.memory_info().rss for p in tree if p.is_running())
            peak_rss = max(peak_rss or 0, rss)
            samples += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        min_available = min(min_available, psutil.virtual_memory().available)
        time.sleep(sample_interval_s)
    out_thread.join(); err_thread.join()
    gpu_stop.set()
    if gpu_thread:
        gpu_thread.join(3)
    ended = time.monotonic()
    source_after = _source_hashes(script_path)
    caveat = "Sampled process and descendants RSS; brief peaks between samples may be missed."
    if peak_rss is None:
        caveat += " No RSS sample was captured; peak RSS is unavailable."
    report = {
        "schema": 1, "started_at_utc": started_utc, "ended_at_utc": datetime.now(timezone.utc).isoformat(),
        "duration_s": round(ended - started, 3), "command": _safe_command(command), "exit_code": child.returncode,
        "source_sha256_before": source_before, "source_sha256_after": source_after,
        "source_unchanged_during_run": source_before == source_after,
        "process_tree_peak_rss_bytes": peak_rss,
        "sample_interval_ms": round(sample_interval_s * 1000), "rss_sample_count": samples,
        "rss_measurement_caveat": caveat,
        "nvidia_vram": gpu_report,
        "minimum_system_available_ram_bytes": min_available,
        "host": {"os": platform.platform(), "python": sys.version, "cpu": platform.processor() or "unknown",
                 "logical_cpu_count": psutil.cpu_count(), "total_ram_bytes": psutil.virtual_memory().total,
                 "gpu": "unknown (not queried)"},
        "offline_environment_requested": True, "python_network_guard_enabled": deny_python_network,
        "network_disconnected_verified": False,
        "credential_env_vars_removed": removed_credentials,
        "network_guard_scope": "Child Python socket connect/connect_ex/sendto, sendmsg where supported, and getaddrinfo/gethostbyname/gethostbyname_ex; native libraries and spawned processes may bypass it.",
        "stdout_file": str(stdout_path), "stderr_file": str(stderr_path),
    }
    (output_dir / "measurement.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if deny_python_network and not attempts_path.exists():
        attempts_path.write_text("[]", encoding="utf-8")
    return report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        raise SystemExit("Usage: measure_run.py --output-dir DIR [--deny-python-network] -- PYTHON SCRIPT [ARGS...] | PYTHON -c CODE [ARGS...]")
    split = argv.index("--")
    wrapper_args, command = argv[:split], argv[split + 1:]
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--deny-python-network", action="store_true")
    parser.add_argument("--sample-nvidia-vram", action="store_true")
    parser.add_argument("--sample-interval-ms", type=int, default=100)
    args = parser.parse_args(wrapper_args)
    report = run(command, args.output_dir, deny_python_network=args.deny_python_network,
                 sample_interval_s=args.sample_interval_ms / 1000, sample_nvidia_vram=args.sample_nvidia_vram)
    print(f"Measurement saved to {args.output_dir / 'measurement.json'}; child exit={report['exit_code']}")
    return report["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
