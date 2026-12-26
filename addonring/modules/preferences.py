# Add-on preferences: settings that belong to the machine, not to a .blend
# file (Edit > Preferences > Add-ons > AddonRing).
import os
from pathlib import Path

import bpy
from bpy.props import StringProperty

from . import update_folders

# The preferences are looked up by the extension's package name
# ("bl_ext.<repository>.addonring"), i.e. the parent of this package.
ADDON_PACKAGE = __package__.rpartition(".")[0]

# Courses never go in the hub: this folder is proposed for them.
DEFAULT_COURSES_DIRECTORY = str(update_folders.downloads_folder(
    Path.home(), Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"))
    / "Blender courses")


def running_install() -> Path:
    return Path(bpy.app.binary_path).resolve().parent


# Next to the running Blender. Blender saves a folder only once changed, so
# an untouched one follows the Blender it is read from.
DEFAULT_UPDATE_FOLDERS = update_folders.default_folders(running_install())
# Single hub decided on 17/12 (no more per-version hubs), next to the Blenders.
DEFAULT_HUB_DIRECTORY = str(running_install().parent / "hub")


def _redraw_panel(self, context):
    """The panel is in another window: its "No Superhive API key" goes at once."""
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


class ADDONRING_AP_preferences(bpy.types.AddonPreferences):
    bl_idname = ADDON_PACKAGE

    hub_directory: StringProperty(
        name="Hub folder",
        description="Folder holding the downloaded plugin archives and hub.json",
        subtype='DIR_PATH',
        default=DEFAULT_HUB_DIRECTORY,
    )
    # 17/12: the key lives here, pasted by hand, not in a file next to
    # the code. Blender saves it in userpref.blend (not encrypted); the
    # field only hides it on screen. Used by Refresh only.
    superhive_api_key: StringProperty(
        name="Superhive API key",
        description="Used by Refresh. Paste your Superhive API key here.",
        subtype='PASSWORD',
        update=_redraw_panel,
    )
    courses_directory: StringProperty(
        name="Courses folder",
        description="Where the courses and the videos go, one folder per product. "
                    "They are too heavy for the hub",
        subtype='DIR_PATH',
        default=DEFAULT_COURSES_DIRECTORY,
    )

    # Blender updates.
    versions_directory: StringProperty(
        name="New Blender versions",
        description="Folder where a new Blender series gets its own blender-X.Y folder",
        subtype='DIR_PATH',
        default=str(DEFAULT_UPDATE_FOLDERS.versions),
    )
    launchers_directory: StringProperty(
        name="Launchers",
        description="Folder where the .desktop launcher of a new series is created",
        subtype='DIR_PATH',
        default=str(DEFAULT_UPDATE_FOLDERS.launchers),
    )
    icons_directory: StringProperty(
        name="Launcher icons",
        description="Folder of the SVG icons offered next to the major update button",
        subtype='DIR_PATH',
        default=str(DEFAULT_UPDATE_FOLDERS.icons),
    )
    backups_directory: StringProperty(
        name="Backups",
        description="Folder of the archives made before a minor update",
        subtype='DIR_PATH',
        default=str(DEFAULT_UPDATE_FOLDERS.backups),
    )

    def draw(self, context):
        self.layout.prop(self, "hub_directory")
        self.layout.prop(self, "superhive_api_key")
        _draw_key_notice(self.layout)
        self.layout.prop(self, "courses_directory")
        _draw_update_folders(self.layout, self)


# How to get the key. Steps taken from the old tool's guide
# (Blender_Mise a jour/DOCS.md, "Étape 2"): avatar > Settings > API Tokens.
SUPERHIVE_URL = "https://superhivemarket.com"
KEY_NOTICE = (
    "How to get your Superhive API key:",
    "1. Log in on superhivemarket.com",
    "2. Click your avatar > Settings > API Tokens",
    "3. Click Generate New Token and copy it (it is shown only once)",
    "4. Paste it in the field above",
    "Blender saves it in userpref.blend in plain text.",
)


def _draw_key_notice(layout):
    box = layout.box()
    column = box.column(align=True)
    for index, line in enumerate(KEY_NOTICE):
        column.label(text=line, icon='INFO' if index == 0 else 'BLANK1')
    box.operator("wm.url_open", text="Open superhivemarket.com",
                 icon='URL').url = SUPERHIVE_URL


def _draw_update_folders(layout, preferences):
    """Editable; a folder that cannot be used is shown in red."""
    folders = read_update_folders(preferences)
    install = running_install()
    box = layout.box()
    box.label(text="Blender updates: where files go", icon='INFO')
    for name, problem in (
            ("versions_directory", update_folders.versions_problem(folders.versions, install)),
            ("launchers_directory", update_folders.launchers_problem(folders.launchers)),
            ("icons_directory", update_folders.icons_problem(folders.icons)),
            ("backups_directory", update_folders.backups_problem(folders.backups, install))):
        column = box.column(align=True)
        column.alert = bool(problem)
        column.prop(preferences, name)
        if problem:
            column.label(text=problem, icon='ERROR')


def _folder(value: str, default: Path) -> Path:
    """An emptied field means the default folder."""
    return Path(bpy.path.abspath(value)).expanduser() if value.strip() else default


def read_update_folders(preferences) -> update_folders.UpdateFolders:
    default = update_folders.default_folders(running_install())
    return update_folders.UpdateFolders(
        versions=_folder(preferences.versions_directory, default.versions),
        launchers=_folder(preferences.launchers_directory, default.launchers),
        icons=_folder(preferences.icons_directory, default.icons),
        backups=_folder(preferences.backups_directory, default.backups))


def get_update_folders(context) -> update_folders.UpdateFolders:
    return read_update_folders(get_preferences(context))


def get_preferences(context):
    """Preferences of this extension."""
    return context.preferences.addons[ADDON_PACKAGE].preferences


def register():
    bpy.utils.register_class(ADDONRING_AP_preferences)


def unregister():
    bpy.utils.unregister_class(ADDONRING_AP_preferences)
