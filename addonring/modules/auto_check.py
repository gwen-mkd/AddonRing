# Reads the hub folder by itself once Blender is open: zips dropped in the hub
# show up without a click. Local files only, never Superhive nor any network.
# Opening the archives is the slow part: a thread that never touches bpy does
# it and leaves the answers in hub_index's cache, so run_check() that follows in
# the main thread is immediate.
import threading
from pathlib import Path

import bpy

from . import hub_index
from .operators import hub_directory, run_check
from .properties import get_state

# Let Blender finish opening before anything else.
START_DELAY_SECONDS = 2.0
POLL_SECONDS = 0.25

_job = {"thread": None, "ready": False}


def _read(hub: Path) -> None:
    try:
        hub_index.scan_hub(hub)
        _job["ready"] = True
    except OSError:
        # Nobody asked for this check: Refresh tells what is wrong.
        pass


def _show_when_done():
    if _job["thread"].is_alive():
        return POLL_SECONDS
    context = bpy.context
    # A click on Refresh meanwhile is at least as recent.
    if _job["ready"] and not get_state(context).is_ready():
        run_check(context)
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
    return None


def _start():
    hub = hub_directory(bpy.context)
    if get_state(bpy.context).is_ready() or not hub.is_dir():
        return None
    _job.update(ready=False, thread=threading.Thread(target=_read, args=(hub,), daemon=True))
    _job["thread"].start()
    bpy.app.timers.register(_show_when_done, first_interval=POLL_SECONDS, persistent=True)
    return None


def register():
    if not bpy.app.background:
        bpy.app.timers.register(_start, first_interval=START_DELAY_SECONDS, persistent=True)


def unregister():
    for function in (_start, _show_when_done):
        if bpy.app.timers.is_registered(function):
            bpy.app.timers.unregister(function)
