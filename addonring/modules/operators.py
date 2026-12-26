# run_check() reads the hub folder and rebuilds the list, without any network.
# "Check Blender updates" only reads the public release list. The buttons
# that write the user's choices to catalog.json are in catalog_operators.py.
import sys
import time
from pathlib import Path

import addon_utils
import bpy
from bpy.props import StringProperty

from . import blender_release, category_icons, hub_catalog, hub_list, report, repositories
from .preferences import get_preferences
from .properties import CATEGORY_SEPARATOR, ROWS_FORMAT, get_state

# Parts of Blender that are add-ons only by their form.
INTERNAL_ADDONS = {"bl_pkg", "cycles", "hydra_storm", "pose_library", "ui_translate"}
MAPPING_PATH = Path(__file__).resolve().parent.parent / "data" / "mapping.json"


def _installed_folders() -> tuple[Path | None, Path | None]:
    """Legacy add-ons folder and extensions root of the running Blender.

    Asking Blender (instead of building paths by hand) keeps this right in
    portable mode and in a normal install alike.
    """
    addons = bpy.utils.user_resource('SCRIPTS', path="addons")
    extensions = bpy.utils.user_resource('EXTENSIONS')
    return (Path(addons) if addons else None, Path(extensions) if extensions else None)


def hub_directory(context) -> Path:
    return Path(bpy.path.abspath(get_preferences(context).hub_directory))


_ROW_FIELDS = ("name", "key", "plugin_id", "group", "child", "children", "item_type",
               "installed_version", "available", "state", "action", "note", "problem", "issue", "ignored", "title",
               "slug", "whole_product", "hub_file", "filename", "file_id", "order_item_id",
               "size_text", "version_title", "blender_min", "blender_range", "install_kind",
               "install_dir", "hub_folder", "can_try", "on_trial", "official", "product_files",
               "files_known", "files_to_get", "last_update", "no_longer_sold", "source")
_VERSION_FIELDS = ("hub_file", "version", "blender_range", "platforms", "package", "module",
                   "has_compiled", "problem", "issue", "installed")
MEGABYTE = 1024 * 1024


def _fill_rows(state, rows: list[dict]) -> None:
    # Keep the selection and the opened lines across refreshes (found again
    # by key), so editing a line does not jump to another one.
    selected = state.active_item()
    selected_key = selected.key if selected else ""
    expanded = {row.key for row in state.rows if row.expanded}
    state.rows.clear()
    state.versions.clear()
    for index, row in enumerate(rows):
        for version in row.get("versions", ()):
            entry = state.versions.add()
            entry.owner_key = row["key"]
            for field in _VERSION_FIELDS:
                setattr(entry, field, version[field])
        item = state.rows.add()
        for field in _ROW_FIELDS:
            if field in row:
                setattr(item, field, row[field])
        item.size_mb = row["size"] / MEGABYTE
        item.product_size_mb = row.get("product_size", 0) / MEGABYTE
        item.categories = CATEGORY_SEPARATOR.join(row.get("categories", ()))
        item.paths = "\n".join(row.get("paths", ()))
        if row["key"] == selected_key:
            state.active_row = index
    # Last: the update callback reads the finished list.
    for item in state.rows:
        if item.key in expanded and item.children:
            item.expanded = True


def _fill_names(collection, names: list[str]) -> None:
    collection.clear()
    for name in names:
        collection.add().name = name


def _status_lines(rows: list[dict], hub_files: int, hub_size: int, sources: set) -> list[str]:
    """Counters of the info tooltip, one fact per line."""
    heads = [row for row in rows if not row["child"]]
    shown = [row for row in heads if not row["ignored"] and row["source"] in sources]

    def count(test):
        return sum(1 for row in shown if test(row))
    return [f"{count(lambda row: row['install_kind'])} installed plugins, "
            f"{count(lambda row: row['action'] == hub_list.ACTION_UPDATE)} update(s) available",
            f"{count(lambda row: not row['install_kind'])} other products",
            f"{sum(1 for row in heads if row['ignored'])} ignored",
            f"Hub folder: {hub_files} archives, {hub_size / 1024 ** 3:.1f} GB"]


def declared_repositories() -> dict[str, dict]:
    """The extension repositories of Blender, by folder name. Only read."""
    return {Path(repository.directory).name: {
                "name": repository.name, "system": repository.source == 'SYSTEM',
                "directory": repository.directory if repository.enabled else "",
                "remote": bool(repository.use_remote_url),
                "official": bool(repository.use_remote_url
                                 and report.is_official_repository(repository.remote_url))}
            for repository in bpy.context.preferences.extensions.repos if repository.directory}


def built_in_addons() -> list[dict]:
    """Records of the enabled add-ons that come with Blender, without its
    internal tools: they have no tab nor menu to sort."""
    root, records = Path(bpy.utils.system_resource('SCRIPTS')), []
    for name in bpy.context.preferences.addons.keys():
        path = Path(getattr(sys.modules.get(name), "__file__", None) or "")
        if (name in INTERNAL_ADDONS or name.startswith("io_")
                or not path.is_relative_to(root)):
            continue
        info = addon_utils.module_bl_info(sys.modules[name])
        records.append({"id": name, "name": str(info.get("name") or name),
                        "version": info.get("version"), "kind": repositories.BUILT_IN,
                        "readable": True, "path": str(path.parent)})
    return records


def run_check(context) -> tuple[str, str]:
    """Rebuild the panel from disk; returns (report level, message).

    Shared by "Refresh" and by every button that edits catalog.json, so the
    list always shows what is really on disk.
    """
    state = get_state(context)
    hub = hub_directory(context)
    # A format 1 catalog.json (Archived, course flags) is rewritten once in
    # format 2, after a backup; nothing happens afterwards.
    try:
        hub_catalog.migrate_file(hub, time.strftime("%Y%m%d-%H%M%S"))
    except hub_catalog.CatalogError as error:
        state.status = str(error)
        state.status_warning = True
        return 'ERROR', state.status
    addons_dir, extensions_root = _installed_folders()
    result = hub_list.read(addons_dir, extensions_root, hub, MAPPING_PATH, bpy.app.version,
                           platform=report.current_platform(),
                           declared=declared_repositories(), built_in=built_in_addons())
    _fill_names(state.categories, result["categories"])
    for category in state.categories:
        category.icon = category_icons.known(result["category_icons"].get(category.name, ""))
    _fill_names(state.labels, result["labels"])
    state.repositories.clear()
    for choice in result["repositories"]:
        item = state.repositories.add()
        for field, value in choice.items():
            setattr(item, field, value)
    _fill_rows(state, result["rows"])
    state.checked = True
    state.rows_format = ROWS_FORMAT
    if not result["hub_found"]:
        state.status = f"Hub folder not found: {hub}"
        state.status_warning = True
        return 'WARNING', state.status
    lines = _status_lines(result["rows"], result["hub_files"], result["hub_size"], {
        choice["key"] for choice in result["repositories"] if choice["shown"]})
    state.status = "\n".join(lines)
    state.status_warning = False
    # An unreadable catalog.json shows up as an empty one: say so at once,
    # before a click tries to save over it (audit 24/12).
    problem = hub_catalog.catalog_problem(hub)
    if problem:
        state.status = "\n".join([problem] + lines)
        state.status_warning = True
        return 'WARNING', problem
    return 'INFO', ", ".join(lines)


def _format_release(version) -> str:
    return ".".join(str(part) for part in version) if version else "None"


def show_blender_updates(state, updates: dict) -> None:
    """Put the answer of blender_release.check_updates in the panel."""
    state.releases_checked = True
    state.minor_update = _format_release(updates["minor"])
    state.major_update = _format_release(updates["major"])
    state.release_status = ""


class ADDONRING_OT_hub_info(bpy.types.Operator):
    """Counters of the list"""

    bl_idname = "addonring.hub_info"
    bl_label = "Counts"
    # Only an info icon: Blender labels cannot carry a tooltip, buttons can.
    bl_options = {'INTERNAL'}

    @classmethod
    def description(cls, context, properties):
        return get_state(context).status or "Press Refresh first"

    def execute(self, context):
        return {'CANCELLED'}


class ADDONRING_OT_check_blender_updates(bpy.types.Operator):
    """Look for a new version of Blender itself, on blender.org. Downloads nothing.
    For your plugins, use the Refresh button below"""

    bl_idname = "addonring.check_blender_updates"
    bl_label = "Check Blender updates"

    def execute(self, context):
        state = get_state(context)
        # Blender's own switch for internet access must be respected by
        # every extension (Preferences > System > Network).
        if not bpy.app.online_access:
            self.report({'WARNING'}, "Online access is disabled in Preferences > System")
            return {'CANCELLED'}
        try:
            updates = blender_release.check_updates(tuple(bpy.app.version))
        except blender_release.ReleaseCheckError as error:
            state.release_status = str(error)
            self.report({'ERROR'}, state.release_status)
            return {'CANCELLED'}
        show_blender_updates(state, updates)
        return {'FINISHED'}


class ADDONRING_OT_choose_hub_folder(bpy.types.Operator):
    """Pick the hub folder in Blender's file browser, then check again"""

    bl_idname = "addonring.choose_hub_folder"
    bl_label = "Choose hub folder"

    directory: StringProperty(subtype='DIR_PATH')

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        # Stored in the add-on preferences: it belongs to this machine,
        # not to a .blend file.
        get_preferences(context).hub_directory = self.directory
        level, message = run_check(context)
        self.report({level}, message)
        return {'FINISHED'}


CLASSES = (ADDONRING_OT_hub_info, ADDONRING_OT_check_blender_updates,
           ADDONRING_OT_choose_hub_folder)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
