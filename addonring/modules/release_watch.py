# The panel says by itself that a Blender update exists: one
# read of the public release list per Blender start, without any click.
# The network read runs in a thread that never touches bpy; an app timer
# shows its answer. The globe button stays for a check on demand.
import threading

import bpy

from . import blender_release
from .operators import show_blender_updates
from .properties import get_state

# Let Blender finish opening before anything else.
START_DELAY_SECONDS = 3.0
POLL_SECONDS = 0.5

_check = {"thread": None, "updates": None}


def _read(current: tuple[int, int, int]) -> None:
    try:
        _check["updates"] = blender_release.check_updates(current)
    except blender_release.ReleaseCheckError:
        # Nobody asked for this check: no error shown, the globe tells why.
        _check["updates"] = None


def _show_when_done():
    if _check["thread"].is_alive():
        return POLL_SECONDS
    context = bpy.context
    # A click on the globe meanwhile is at least as recent.
    if _check["updates"] and not get_state(context).releases_checked:
        show_blender_updates(get_state(context), _check["updates"])
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
    return None


def _start():
    # Blender's own switch for internet access (Preferences > System).
    if not bpy.app.online_access:
        return None
    _check.update(updates=None, thread=threading.Thread(
        target=_read, args=(tuple(bpy.app.version),), daemon=True))
    _check["thread"].start()
    bpy.app.timers.register(_show_when_done, first_interval=POLL_SECONDS, persistent=True)
    return None


def register():
    if not bpy.app.background:
        bpy.app.timers.register(_start, first_interval=START_DELAY_SECONDS, persistent=True)


def unregister():
    for function in (_start, _show_when_done):
        if bpy.app.timers.is_registered(function):
            bpy.app.timers.unregister(function)
