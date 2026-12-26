# Network work of the window: it runs in a thread that never touches bpy and
# only puts messages in a queue, read by a modal timer operator in the main
# thread (Blender's data is not thread-safe). One job at a time.
import queue
import threading
import time

import bpy

from . import superhive_api
from .operators import hub_directory
from .preferences import get_preferences
from .properties import get_state

TIMER_SECONDS = 0.25
NO_KEY_MESSAGE = ("No Superhive API key: paste it in Edit > Preferences > Add-ons > "
                  "AddonRing")
BUSY_MESSAGE = "A reading or a download is already running"
OFFLINE_MESSAGE = "Online access is disabled in Preferences > System"

# The event lets the Cancel button stop the job.
_worker = {"thread": None, "installing": False, "cancel": threading.Event(), "queue": queue.Queue()}


def _user_agent() -> str:
    # Generic on purpose: no user name nor machine name leaves this computer.
    return f"AddonRing (Blender {bpy.app.version_string})"


# Replaced by the Blender smoke test with a fake client: no network there.
CLIENT_FACTORY = superhive_api.SuperhiveClient


def client(context):
    return CLIENT_FACTORY(get_preferences(context).superhive_api_key.strip(), _user_agent())


def timestamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")


def redraw(context) -> None:
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def is_busy() -> bool:
    thread = _worker["thread"]
    return _worker["installing"] or bool(thread and thread.is_alive())


def set_installing(installing: bool) -> None:
    """Update all installs in the main thread, one plugin at each step."""
    if installing:
        _worker["cancel"] = threading.Event()
    _worker["installing"] = installing


def is_cancelled() -> bool:
    return _worker["cancel"].is_set()


def start_problem(context) -> str:
    """Why a network step cannot start now ("" when it can)."""
    if is_busy():
        return BUSY_MESSAGE
    # Blender's own switch for internet access (Preferences > System).
    if not bpy.app.online_access:
        return OFFLINE_MESSAGE
    if not hub_directory(context).is_dir():
        return f"Hub folder not found: {hub_directory(context)}"
    if not get_preferences(context).superhive_api_key.strip():
        return NO_KEY_MESSAGE
    return ""


def set_message(state, text: str, warning: bool) -> None:
    state.sync_message = text
    state.sync_message_warning = warning


class WorkerOperator:
    """Starts work(post, cancelled) in a thread, then follows it with a timer.

    post(kind, payload) puts a message in the queue: "progress" (text, done,
    total), "item" (one result among many), "done" (result) or "error" (message).
    """

    _timer = None

    def start(self, context, work) -> set[str]:
        cancel, messages = threading.Event(), queue.Queue()

        def run():
            try:
                messages.put(("done", work(lambda kind, payload: messages.put((kind, payload)),
                                           cancel.is_set)))
            except superhive_api.SuperhiveError as error:
                messages.put(("error", str(error)))
            except Exception as error:  # noqa: BLE001 - never die silently in a thread
                messages.put(("error", f"Unexpected error: {type(error).__name__}: {error}"))

        _worker.update(cancel=cancel, queue=messages,
                       thread=threading.Thread(target=run, daemon=True))
        state = get_state(context)
        state.sync_running = True
        set_message(state, "", False)
        _worker["thread"].start()
        self._follow(context)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def _follow(self, context):
        self._timer = context.window_manager.event_timer_add(TIMER_SECONDS,
                                                             window=context.window)

    def modal(self, context, event):
        if event.type != 'TIMER':
            return {'PASS_THROUGH'}
        state = get_state(context)
        while True:
            try:
                kind, payload = _worker["queue"].get_nowait()
            except queue.Empty:
                break
            if kind == "progress":
                state.sync_progress, done, total = payload
                state.sync_factor = done / total if total else 0.0
            elif kind == "item":
                self.receive(context, payload)
            elif kind in ("done", "error"):
                self._stop(context)
                if kind == "done":
                    self.finish(context, payload)
                else:
                    self.stopped(context)
                    message = "Cancelled" if payload == "Cancelled" else payload
                    set_message(state, message, payload != "Cancelled")
                    self.report({'WARNING'}, message)
                redraw(context)
                return {'FINISHED'}
        redraw(context)
        return {'PASS_THROUGH'}

    def cancel(self, context):
        # Blender stops modal operators on file load: stop the worker too.
        _worker["cancel"].set()
        self._stop(context)

    def _stop(self, context):
        if self._timer:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        state = get_state(context)
        state.sync_running = False
        state.sync_progress = ""
        state.sync_factor = 0.0

    def receive(self, context, item):
        """A result that comes before the end (see on_item)."""

    def stopped(self, context):
        """Cancelled or failed: keep what was already received."""

    def finish(self, context, result):
        raise NotImplementedError


class ADDONRING_OT_cancel(bpy.types.Operator):
    """Stop the reading or the download (files already downloaded are kept)"""

    bl_idname = "addonring.cancel"
    bl_label = "Cancel"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        _worker["cancel"].set()
        get_state(context).sync_progress = "Cancelling..."
        return {'FINISHED'}


def register():
    bpy.utils.register_class(ADDONRING_OT_cancel)


def unregister():
    # A running worker would post into a dead operator: stop it.
    _worker["cancel"].set()
    bpy.utils.unregister_class(ADDONRING_OT_cancel)
