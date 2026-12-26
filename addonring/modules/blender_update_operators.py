# "Update to 5.2.6" (minor, in place) and "Install 5.3.1" (major, next to
# this one), 25/12: buttons and progress.
# blender_update and blender_install do the work in a thread that never touches bpy; a
# persistent app timer only refreshes the panel, so opening another .blend
# during the download does not stop anything.
import re
import threading
from pathlib import Path

import bpy
from bpy.props import StringProperty

from . import blender_install, blender_update, launcher, launcher_icons, update_folders
from .preferences import get_update_folders, running_install
from .properties import get_state

TIMER_SECONDS = 0.5
_VERSION = re.compile(r"\d+\.\d+\.\d+")

# One update at a time. Not in the window manager: it survives a file load.
_job = {"thread": None, "cancel": threading.Event(), "progress": "", "error": ""}


def _current() -> tuple[int, int, int]:
    return tuple(bpy.app.version)


def _parse(text: str) -> tuple[int, int, int] | None:
    return tuple(int(part) for part in text.split(".")) if _VERSION.fullmatch(text) else None


def _is_busy() -> bool:
    return bool(_job["thread"] and _job["thread"].is_alive())


def _redraw() -> None:
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def _follow():
    _redraw()
    return TIMER_SECONDS if _is_busy() else None


def _start(work) -> None:
    """Run work(progress, cancelled) in a thread; its error goes to the panel."""
    cancel = threading.Event()

    def progress(text: str) -> None:
        _job["progress"] = text

    def run() -> None:
        try:
            work(progress, cancel.is_set)
        except blender_update.BlenderUpdateError as error:
            _job["error"] = "" if str(error) == blender_update.CANCELLED else str(error)
        except Exception as error:  # noqa: BLE001 - never die silently in a thread
            _job["error"] = f"Unexpected error: {type(error).__name__}: {error}"

    _job.update(cancel=cancel, progress="Starting...", error="",
                thread=threading.Thread(target=run, daemon=True))
    _job["thread"].start()
    bpy.app.timers.register(_follow, first_interval=TIMER_SECONDS, persistent=True)


def _problem() -> str:
    if bpy.app.background:
        return "Not available in background mode"
    if _is_busy():
        return "An update is already being prepared"
    return blender_update.install_problem(running_install(), _current()[:2])


def _draw_explanation(layout, lines) -> None:
    column = layout.column(align=True)
    for line in lines:
        column.label(text=line)


class ADDONRING_OT_update_blender(bpy.types.Operator):
    """Download this version, then replace Blender once you close it.
    Plugins and preferences stay in place"""

    bl_idname = "addonring.update_blender"
    bl_label = "Update Blender"
    bl_options = {'INTERNAL'}

    version: StringProperty()

    def invoke(self, context, event):
        problem = _problem()
        if not problem and not bpy.app.online_access:
            problem = "Online access is disabled in Preferences > System"
        if not problem:
            problem = update_folders.backups_problem(
                get_update_folders(context).backups, running_install())
        if problem:
            self.report({'ERROR'}, problem)
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(
            self, width=460, title=f"Update Blender to {self.version}?", confirm_text="Update")

    def draw(self, context):
        _draw_explanation(self.layout, (
            f"Blender {bpy.app.version_string} will be replaced by {self.version}.",
            "You can keep working during the download (about 400 MB).",
            "Then save and close Blender: it is replaced and opens again.",
            "Plugins and preferences are not touched.",
            f"The current version is saved in an archive in {get_update_folders(context).backups}"))

    def execute(self, context):
        target, current = _parse(self.version), _current()
        # Minor only: another series needs a new install next to this one.
        if not target or target[:2] != current[:2] or target <= current:
            self.report({'ERROR'}, f"{self.version} is not a minor update of this Blender")
            return {'CANCELLED'}
        install, config = running_install(), Path(bpy.utils.user_resource('CONFIG'))
        backups = get_update_folders(context).backups
        _start(lambda progress, cancelled: blender_update.prepare_update(
            install, current, target, config, progress, cancelled, backups=backups))
        return {'FINISHED'}


class ADDONRING_OT_install_blender(bpy.types.Operator):
    """Install this version in its own folder next to this Blender, with a
    copy of your plugins and preferences. This Blender is not changed"""

    bl_idname = "addonring.install_blender"
    bl_label = "Install Blender"
    bl_options = {'INTERNAL'}

    version: StringProperty()

    @classmethod
    def description(cls, context, properties):
        """The usual tooltip, then why the old Blender is kept."""
        target = _parse(properties.version)
        if not target:
            return cls.__doc__
        old, new = _current(), target
        return (f"{cls.__doc__}.\nNew version ({old[0]}.{old[1]} to {new[0]}.{new[1]}): some "
                "plugins may stop working, so your current Blender is kept")

    def invoke(self, context, event):
        version = _parse(self.version)
        problem = "An update is already being prepared" if _is_busy() else ""
        if not problem and not bpy.app.online_access:
            problem = "Online access is disabled in Preferences > System"
        if not problem:
            problem = (blender_install.install_problem(
                running_install(), version, get_update_folders(context)) if version
                       else "Check Blender updates first")
        if problem:
            self.report({'ERROR'}, problem)
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(
            self, width=460, title=f"Install Blender {self.version}?", confirm_text="Install")

    def draw(self, context):
        version = _parse(self.version)
        folders = get_update_folders(context)
        target = blender_install.target_folder(folders.versions, version)
        desktop = launcher.launcher_path(folders.launchers, version)
        icon = launcher_icons.chosen_icon(get_state(context))
        _draw_explanation(self.layout, (
            f"New folder: {target}",
            "The portable folder is copied: every plugin and the saved preferences.",
            "Unsaved preferences are not copied: save them first.",
            f"Blender {bpy.app.version_string} stays as it is. You can keep working.",
            f"Launcher: {desktop} " + ("(already there, kept as it is)" if desktop.exists()
                                       else f"(icon: {icon.stem if icon else 'official'})")))

    def execute(self, context):
        target, install = _parse(self.version), running_install()
        icon = launcher_icons.chosen_icon(get_state(context))
        folders = get_update_folders(context)
        if not target or target[:2] <= _current()[:2]:
            self.report({'ERROR'}, f"{self.version} is not a newer Blender series")
            return {'CANCELLED'}
        _start(lambda progress, cancelled: blender_install.install_next_to(
            install, target, progress, cancelled, folders=folders, icon=icon))
        return {'FINISHED'}


class ADDONRING_OT_update_blender_cancel(bpy.types.Operator):
    """Stop the Blender update: nothing has been replaced yet"""

    bl_idname = "addonring.update_blender_cancel"
    bl_label = "Cancel"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        _job["cancel"].set()
        if not _is_busy():
            blender_update.cancel_waiting(running_install())
        return {'FINISHED'}


def _draw_running(layout) -> bool:
    """Progress or waiting line with Cancel; False when nothing is going on."""
    waiting = "" if _is_busy() else blender_update.waiting_version(running_install())
    if not _is_busy() and not waiting:
        return False
    if waiting:
        layout.label(text=f"Blender {waiting} is ready", icon='CHECKMARK')
        layout.label(text="Save your work and close Blender: it will open again")
    else:
        layout.label(text=_job["progress"], icon='SORTTIME')
    layout.operator(ADDONRING_OT_update_blender_cancel.bl_idname, icon='CANCEL')
    return True


def draw_update(layout, state) -> None:
    """Below the Blender line: update button, progress, last result, major install."""
    if _draw_running(layout):
        return
    if _job["error"]:
        layout.label(text=_job["error"], icon='ERROR')
    else:
        result = blender_update.last_result(running_install())
        if result:
            layout.label(text=str(result.get("message", "")),
                         icon='CHECKMARK' if result.get("ok") else 'ERROR')
    target = _parse(state.minor_update) if state.releases_checked else None
    if target and target > _current():
        layout.operator(ADDONRING_OT_update_blender.bl_idname, icon='IMPORT',
                        text=f"Update to {state.minor_update}").version = state.minor_update
    _draw_major(layout, state)


def _draw_major(layout, state) -> None:
    """Install button of the newer series, or where it already is."""
    target = _parse(state.major_update) if state.releases_checked else None
    if not target or target[:2] <= _current()[:2]:
        return
    folder = blender_install.target_folder(get_update_folders(bpy.context).versions, target)
    if folder.exists():
        layout.label(text=f"Blender {target[0]}.{target[1]} is in {folder}", icon='CHECKMARK')
        return
    row = layout.row(align=True)
    row.operator(ADDONRING_OT_install_blender.bl_idname, icon='IMPORT',
                 text=f"Install {state.major_update} next to this version"
                 ).version = state.major_update
    # Icon of the launcher created with the new version.
    row.prop(state, "launcher_icon", text="")


CLASSES = (ADDONRING_OT_update_blender, ADDONRING_OT_install_blender,
           ADDONRING_OT_update_blender_cancel)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    # A reload would lose the running download: stop it cleanly. A helper
    # already waiting for Blender to close is separate and goes on.
    _job["cancel"].set()
    if bpy.app.timers.is_registered(_follow):
        bpy.app.timers.unregister(_follow)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
