"""Coordinate a desktop-only listener with an incoming MCP stdio owner."""
from contextlib import ExitStack
from pathlib import Path
import fcntl
import json
import os
import time
import threading
from setup_local import STATE


def start(api, standalone):
    lock = (STATE/"listener.lock").open("a")
    claim = STATE/"claim"
    if not standalone:
        claim.touch()
    for i in range(50):
        try:
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except BlockingIOError:
            time.sleep(.1)
    else:
        raise RuntimeError("Другой процесс RoLink уже обслуживает MCP")
    claim.unlink(missing_ok=True)
    stopped = threading.Event()
    def manage():
        token=(STATE/"token").read_text()
        with ExitStack() as stack:
            listening=False
            while not stopped.is_set():
                if standalone and claim.exists():
                    return
                enabled=not (STATE/"paused").exists()
                error=""
                if enabled and not listening:
                    try:
                        stack.enter_context(api.serve(token,proof=(STATE/"proof").read_text()))
                        listening=True
                    except OSError:
                        error="Порт 38741 занят или недоступен"
                elif not enabled and listening:
                    stack.close()
                    with api.bridge.cv:
                        api.bridge.live.clear()
                        api.bridge.plans.clear()
                    listening=False
                status=dict(at=time.time(),listener=listening,stdio=not standalone,
                            error=error,projects=api.projects(),selected=api.bridge.selected)
                tmp=STATE/"status.tmp"
                tmp.write_text(json.dumps(status))
                tmp.replace(STATE/"status")
                if standalone and not enabled: return
                stopped.wait(.45)
    if standalone:
        manage()
    else:
        worker=threading.Thread(target=manage,daemon=True)
        worker.start()
        try:
            api.mcp.run(transport="stdio")
        finally:
            stopped.set()
            worker.join(2)
    lock.close()
