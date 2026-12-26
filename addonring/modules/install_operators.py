# Install (update, downgrade) and uninstall buttons. Both go through
# Blender's own operators so its checks and its bookkeeping stay those of a
# manual install; both always ask first.
# Hub files are never deleted: an install only reads the archive.
import sys
from pathlib import Path

import addon_utils
import bpy
from bpy.props import StringProperty

from . import restart, worker
from .hub_index import PACKAGE_EXTENSION, PACKAGE_LEGACY, is_damaged
from .installed_scan import extension_version, legacy_version
from .operators import hub_directory, run_check
from .properties import get_state
from .restart import purge_modules
from .version_compare import compare_versions

# The repository Blender itself installs "from disk" into by default.
DEFAULT_REPOSITORY = "user_default"
EXTENSION_PACKAGE_ROOT = "bl_ext"
REFUSED = "Blender refused this archive, it may be damaged"

# {plugin: ("updated", reasons to restart)}, kept in memory only: a restart clears
# them, which is exactly when they stop being true.
_restarts: dict[str, tuple[str, list[str]]] = {}


def restarts() -> dict[str, tuple[str, list[str]]]:
    return dict(_restarts)


def _note_restart(name: str, verb: str, reasons: list[str]) -> None:
    if reasons:
        known = _restarts.pop(name, ("", []))[1]
        _restarts[name] = verb, known + [reason for reason in reasons if reason not in known]


def find_row(state, key: str):
    return next((row for row in state.rows if row.key == key), None)


def _find_version(state, key: str, hub_file: str):
    return next((version for version in state.versions_of(key)
                 if version.hub_file == hub_file), None)


def _repository_of(folder: str):
    """The extension repository holding this installed folder, or None."""
    parent = Path(folder).parent.resolve()
    for repository in bpy.context.preferences.extensions.repos:
        if repository.directory and Path(repository.directory).resolve() == parent:
            return repository
    return None


def _install_repository():
    """user_default when usable, else the first enabled local user repository."""
    local = [repository for repository in bpy.context.preferences.extensions.repos
             if repository.enabled and repository.source == 'USER'
             and not repository.use_remote_url]
    return next((repository for repository in local
                 if repository.module == DEFAULT_REPOSITORY), local[0] if local else None)


def installed_module(row) -> str:
    """Python module name of the installed plugin ("" when not installed)."""
    if not row.install_dir:
        return ""
    folder_name = Path(row.install_dir).name
    if row.install_kind == PACKAGE_EXTENSION:
        repository = _repository_of(row.install_dir)
        return f"{EXTENSION_PACKAGE_ROOT}.{repository.module}.{folder_name}" if repository else ""
    return folder_name


def _is_enabled(module_name: str) -> bool:
    return bool(module_name) and module_name in bpy.context.preferences.addons


def snapshot(row, has_compiled: bool) -> dict:
    """What we need to know before touching a plugin, to judge a restart."""
    module = installed_module(row)
    enabled = _is_enabled(module)
    # Wheels are unpacked for every extension in one shared folder: count
    # them only when this plugin ships compiled code or wheels.
    wheels_dir = bpy.utils.user_resource('EXTENSIONS', path=restart.WHEELS_FOLDER)
    folder_compiled = bool(row.install_dir) and any(
        path.suffix in restart.COMPILED_MODULE_SUFFIXES + (".whl",)
        for path in Path(row.install_dir).rglob("*"))
    use_wheels = has_compiled or folder_compiled
    compiled = enabled and bool(restart.compiled_modules(
        sys.modules, module, wheels_dir if use_wheels else ""))
    return {"module": module, "enabled": enabled, "compiled": compiled,
            "stale": restart.stale_pending(bpy.utils.user_resource('CONFIG'))}


def finish(operator, context, before: dict, new_module: str, expected_enabled: bool,
            legacy_replaced: bool, done: str, notes: list[str], name: str, verb: str) -> set:
    """name, verb: what happened, for the advice to restart ("updated")."""
    reasons = restart.restart_reasons(
        compiled_loaded=before["compiled"], stale_before=before["stale"],
        stale_after=restart.stale_pending(bpy.utils.user_resource('CONFIG')),
        # Loaded, not only listed: a listed add-on may have failed to start.
        expected_enabled=expected_enabled,
        enabled_after=bool(new_module) and addon_utils.check(new_module)[1],
        legacy_loaded_replaced=legacy_replaced)
    _note_restart(name, verb, reasons)
    run_check(context)
    message = " ".join([done] + notes)
    # The panel said "ready to install" until now.
    worker.set_message(get_state(context), message, False)
    if reasons:
        operator.report({'WARNING'}, f"{message} {restart.message({name: (verb, reasons)})}")
    else:
        operator.report({'INFO'}, message)
    return {'FINISHED'}


def _install_extension(row, version, path: Path, before: dict, notes: list[str]) -> str:
    """Blender's "Install from Disk": it disables, unloads, installs and
    enables again an extension that is already there, so no uninstall first."""
    if row.install_kind == PACKAGE_LEGACY and before["enabled"]:
        # Same plugin installed the old way: its classes would clash.
        addon_utils.disable(before["module"], default_set=True)
        purge_modules(before["module"])
        notes.append(f"Legacy add-on '{before['module']}' disabled; its folder is kept "
                     "(remove it by hand if no longer needed).")
    repository = (_repository_of(row.install_dir) if row.install_kind == PACKAGE_EXTENSION
                  else None) or _install_repository()
    if repository is None:
        raise RuntimeError("No local extension repository to install into")
    # A plugin installed but disabled on purpose stays disabled.
    keep_disabled = row.install_kind == PACKAGE_EXTENSION and not before["enabled"]
    bpy.ops.extensions.package_install_files(filepath=str(path), repo=repository.module,
                                             enable_on_install=not keep_disabled,
                                             overwrite=True)
    # Blender says "finished" even for an archive it refused.
    found = extension_version(Path(repository.directory) / version.module)
    if not found or compare_versions(found, version.version) in (-1, 1):
        raise RuntimeError(REFUSED)
    return f"{EXTENSION_PACKAGE_ROOT}.{repository.module}.{version.module}"


def _install_legacy(row, version, before: dict, path: Path, notes: list[str]) -> str:
    """preferences.addon_install replaces the files but not the code in
    memory: disable and unload first."""
    if before["enabled"]:
        # Taken off Blender's list, a plugin loses its preferences (audit 26/12): the
        # same plugin stays on it, only what it replaces leaves.
        addon_utils.disable(before["module"], default_set=before["module"] != version.module)
        purge_modules(before["module"])
        if row.install_kind == PACKAGE_EXTENSION:
            notes.append(f"Extension '{before['module']}' disabled; it stays installed.")
    problem = ""
    try:
        bpy.ops.preferences.addon_install(filepath=str(path), overwrite=True)
    except RuntimeError as error:
        problem = str(error)
    folder = Path(bpy.utils.user_resource('SCRIPTS', path="addons")) / version.module
    keep_disabled = row.install_kind == PACKAGE_LEGACY and not before["enabled"]
    if not keep_disabled and folder.is_dir():
        addon_utils.modules_refresh()
        addon_utils.enable(version.module, handle_error=None,
                           default_set=version.module not in bpy.context.preferences.addons)
    # Blender only prints it when the archive could not be extracted.
    if problem or compare_versions(legacy_version(folder), version.version) in (-1, 1):
        raise RuntimeError(problem or REFUSED)
    return version.module


def _remove_legacy(module_name: str, folder: str) -> None:
    """Blender's own "Remove" of a legacy add-on.

    Its last step redraws the area it was clicked in; without one (script,
    background) it raises after the files are gone, which is not a failure.
    """
    try:
        bpy.ops.preferences.addon_remove(module=module_name)
    except RuntimeError:
        if Path(folder).exists():
            raise


def install_archive(operator, context, key: str, hub_file: str) -> set[str]:
    """Install a hub archive on the line `key`."""
    state = get_state(context)
    row, version = find_row(state, key), _find_version(state, key, hub_file)
    if row is None or version is None:
        operator.report({'ERROR'}, "Entry not found: press Refresh")
        return {'CANCELLED'}
    if version.issue:
        operator.report({'ERROR'}, version.issue)
        return {'CANCELLED'}
    path = hub_directory(context) / hub_file
    if not path.is_file():
        operator.report({'ERROR'}, f"File not found: {path}")
        return {'CANCELLED'}
    if is_damaged(path):
        message = f"{path.name} is damaged: nothing was changed. Download it again"
        worker.set_message(state, message, True)
        operator.report({'ERROR'}, message)
        return {'CANCELLED'}
    before = snapshot(row, version.has_compiled)
    notes: list[str] = []
    try:
        if version.package == PACKAGE_EXTENSION:
            new_module = _install_extension(row, version, path, before, notes)
        else:
            new_module = _install_legacy(row, version, before, path, notes)
    except RuntimeError as error:
        run_check(context)
        worker.set_message(state, f"Install failed: {error}", True)
        operator.report({'ERROR'}, f"Install failed: {error}")
        return {'CANCELLED'}
    same_kind = row.install_kind == version.package
    expected_enabled = not (same_kind and not before["enabled"])
    legacy_replaced = (version.package == PACKAGE_LEGACY and same_kind and before["enabled"])
    return finish(operator, context, before, new_module, expected_enabled, legacy_replaced,
                   f"{row.name} {version.version} installed.", notes, row.name,
                   "updated" if row.install_kind else "installed")


class ADDONRING_OT_install_version(bpy.types.Operator):
    """Install this hub version (update or downgrade): asks first"""

    bl_idname = "addonring.install_version"
    bl_label = "Install version"
    bl_options = {'REGISTER', 'INTERNAL'}

    key: StringProperty()
    hub_file: StringProperty()

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=420, title="Install?",
                                                          confirm_text="Install")

    def draw(self, context):
        state = get_state(context)
        row, version = find_row(state, self.key), _find_version(state, self.key, self.hub_file)
        if row is None or version is None:
            self.layout.label(text="Press Refresh first", icon='ERROR')
            return
        current = row.installed_version if row.install_kind else "not installed"
        self.layout.label(text=f"{row.name}: {current} -> {version.version}")
        self.layout.label(text=self.hub_file, icon='FILE_ARCHIVE')
        if version.problem:
            box = self.layout.box()
            box.alert = True
            box.label(text=f"{version.problem}: Blender may refuse it or it may not work",
                      icon='ERROR')
        if row.install_kind and row.install_kind != version.package:
            self.layout.label(text=f"Installed as {row.install_kind}, this file is "
                                   f"{version.package}: the old one will be disabled",
                              icon='INFO')

    def execute(self, context):
        return install_archive(self, context, self.key, self.hub_file)


class ADDONRING_OT_uninstall(bpy.types.Operator):
    """Uninstall this plugin (the hub files are kept): asks first"""

    bl_idname = "addonring.uninstall"
    bl_label = "Uninstall"
    bl_options = {'REGISTER', 'INTERNAL'}

    key: StringProperty()

    def invoke(self, context, event):
        # Cancel is the default button: Enter pressed by mistake removes nothing.
        return context.window_manager.invoke_props_dialog(
            self, width=420, title="Uninstall?", confirm_text="Uninstall", cancel_default=True)

    def draw(self, context):
        state = get_state(context)
        row = find_row(state, self.key)
        if row is None:
            self.layout.label(text="Press Refresh first", icon='ERROR')
            return
        self.layout.label(text=f"Uninstall {row.name} {row.installed_version}?")
        self.layout.label(text=row.install_dir, icon='FILE_FOLDER')
        kept = state.versions_of(self.key)
        if row.official:
            self.layout.label(text="You can install it again from Get Extensions.", icon='INFO')
        elif any(version.installed for version in kept):
            self.layout.label(text="Its zip stays in the hub: you can install it again",
                              icon='INFO')
        else:
            box = self.layout.box()
            box.alert = True
            box.label(text="No zip of this version in the hub", icon='ERROR')
            box.label(text="Other versions are in the hub, not this one" if kept
                      else "You will not be able to install it again from AddonRing")

    def execute(self, context):
        state = get_state(context)
        row = find_row(state, self.key)
        if row is None or not row.install_kind:
            self.report({'ERROR'}, "Not installed: press Refresh")
            return {'CANCELLED'}
        before = snapshot(row, False)
        try:
            if row.install_kind == PACKAGE_EXTENSION:
                repository = _repository_of(row.install_dir)
                if repository is None:
                    raise RuntimeError(f"No repository holds {row.install_dir}")
                bpy.ops.extensions.package_uninstall(repo_directory=repository.directory,
                                                     pkg_id=Path(row.install_dir).name)
            else:
                _remove_legacy(before["module"], row.install_dir)
        except RuntimeError as error:
            run_check(context)
            worker.set_message(state, f"Uninstall failed: {error}", True)
            self.report({'ERROR'}, f"Uninstall failed: {error}")
            return {'CANCELLED'}
        return finish(self, context, before, "", False, False,
                       f"{row.name} uninstalled.", [], row.name, "uninstalled")


class ADDONRING_OT_restart_info(bpy.types.Operator):
    """Why a restart is needed"""

    bl_idname = "addonring.restart_info"
    bl_label = "Why?"
    # Only an info icon: Blender labels cannot carry a tooltip, buttons can.
    bl_options = {'INTERNAL'}

    @classmethod
    def description(cls, context, properties):
        return ("Save your work, then close Blender and open it again.\n"
                + restart.details(_restarts))

    def execute(self, context):
        return {'CANCELLED'}


CLASSES = (ADDONRING_OT_install_version, ADDONRING_OT_uninstall, ADDONRING_OT_restart_info)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
