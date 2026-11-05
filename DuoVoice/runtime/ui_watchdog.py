"""Local stack traces for a stalled GUI, without recording microphone content."""
from contextlib import contextmanager
from datetime import datetime
import faulthandler
import os
from pathlib import Path
import sys
import time

import psutil

from config import CACHE_DIR


@contextmanager
def watch_gui(log_directory=None, timeout=10):
    """Own the process-global faulthandler timer for this GUI's lifetime."""
    directory = Path(log_directory) if log_directory is not None else CACHE_DIR / "diagnostics"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"gui_{time.time_ns()}_{os.getpid()}.log"
    with path.open("x", encoding="utf-8", buffering=1) as log:
        memory = psutil.virtual_memory()
        log.write(f"GUI started {datetime.now().isoformat()} | Python {sys.version.split()[0]}\n")
        log.write(f"RAM total={memory.total // 1048576} MiB available={memory.available // 1048576} MiB\n")
        log.write(f"UI stall threshold={timeout}s; tracebacks contain stack locations, no audio/transcripts.\n")

        def heartbeat():
            # The native watchdog can dump stacks even when Python/Tk threads deadlock.
            faulthandler.dump_traceback_later(timeout, repeat=False, file=log)

        heartbeat()
        try:
            yield heartbeat
        finally:
            faulthandler.cancel_dump_traceback_later()
            log.write(f"GUI closed {datetime.now().isoformat()}\n")
