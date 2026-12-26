# Results shown in the panel. They live on the WindowManager, not on the
# scene: a check describes this machine, it must not be saved into .blend
# files nor differ from one scene to another. The user's own choices
# (categories, types, ignored entries, product statuses) are stored in the
# hub's catalog.json, never here.
import functools

import bpy
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)

from . import item_types, launcher_icons
from .report import FILTER_ALL

WINDOW_MANAGER_ATTRIBUTE = "addonring"
ALL_CATEGORIES = FILTER_ALL
# Separator used to keep a plugin's categories in one string property.
CATEGORY_SEPARATOR = ", "
# Bumped whenever the row fields change. Rows of an older reading survive an
# add-on Reload with the new fields empty (seen on 17/12: empty key, size
# 0 KB, no type), so such rows are not shown until the next Refresh.
ROWS_FORMAT = 14

# Blender requires the items of a dynamic enum to stay referenced from
# Python, otherwise their labels can turn into garbage in the UI.
_kept_items: dict[str, list] = {}
NEW_LABEL = "NEW_LABEL"
TOGGLE_IGNORED = "TOGGLE_IGNORED"


def _keep(name: str, items: list) -> list:
    if _kept_items.get(name) != items:
        _kept_items[name] = items
    return _kept_items[name]


def _keep_selection_visible(self, context):
    """Closing a line selects it when one of its versions was selected."""
    state = get_state(context)
    active = state.active_item()
    if not self.expanded and active and active.child and active.group == self.key:
        state.active_row = next(index for index, row in enumerate(state.rows)
                                if row.key == self.key)


def _type_items(self, context):
    """Type menu of a line, then Ignore or its opposite, whatever the type."""
    installed = bool(self.install_kind)
    names = [("plugin", "Plugin")] if installed else item_types.all_types(
        [label.name for label in get_state(context).labels])
    items = [(value, name, "Can be installed" if value == "plugin" else
              "Download only", number) for number, (value, name) in enumerate(names)]
    items += [None, (TOGGLE_IGNORED, "Stop ignoring",
                     "Show this line with the others again. Its type is kept", 1000)
              if self.ignored else
              (TOGGLE_IGNORED, "Ignore", "Hide this line and stop reading it on Superhive. "
               "Its type is kept. \"Show ignored\" lists the ignored lines", 1000)]
    if not installed:
        items += [None, (NEW_LABEL, "+ New label...", "Add your own type: download only", 1001)]
    return _keep(f"type-{installed}-{self.ignored}", items)


def _get_type(self) -> int:
    return next((item[3] for item in _type_items(self, bpy.context)
                 if item and item[0] == self.item_type), 0)


def _set_type(self, number: int) -> None:
    value = next(item[0] for item in _type_items(self, bpy.context)
                 if item and item[3] == number)
    # Not now: saving rebuilds the list, and this very line with it.
    from .row_operators import type_chosen
    bpy.app.timers.register(functools.partial(type_chosen, self.key, value), first_interval=0.0)


class ADDONRING_PG_row(bpy.types.PropertyGroup):
    """One line of the list (hub_list): a plugin or product, or one of its
    versions (child), shown when the line is opened."""

    # "name" is the label Blender uses for collection items.
    name: StringProperty(name="Name")
    # Plugin id, "file:<relative path>", "product:<slug>" or "child:...".
    key: StringProperty(name="Key")
    # The same id twice (two copies installed) gives two keys: this one is for
    # catalog.json, the key for the buttons.
    plugin_id: StringProperty(name="Plugin id")
    group: StringProperty(name="Line it belongs to")
    child: BoolProperty(name="Version of the line above")
    children: IntProperty(name="Versions")
    expanded: BoolProperty(name="Versions", update=_keep_selection_visible,
                           description="Show or hide the versions of this plugin")
    item_type: StringProperty(name="Type")
    type_choice: EnumProperty(name="Type", items=_type_items, get=_get_type, set=_set_type,
                              description="Only a Plugin can be installed, any other type "
                                          "is download only")
    installed_version: StringProperty(name="Installed")
    available: StringProperty(name="Available")
    state: StringProperty(name="State")
    action: StringProperty(name="Action", description="update, install, download, choose, "
                                                      "uninstall or none")
    note: StringProperty(name="Hidden in the closed line")
    problem: StringProperty(name="Problem", description="Does not fit this Blender or system")
    issue: StringProperty(name="Issue", description="Why it cannot be installed from here")
    ignored: BoolProperty(name="Ignored")
    categories: StringProperty(name="Categories")
    title: StringProperty(name="Product", description="Superhive product the file came with")
    slug: StringProperty(name="Superhive product")
    whole_product: BoolProperty(name="Only line of its product")
    # Hub, repository of Blender... (see repositories.py).
    source: StringProperty(name="Source")
    # File offered by the action: in the hub, or on Superhive.
    hub_file: StringProperty(name="Hub file", description="Path inside the hub")
    filename: StringProperty(name="File")
    file_id: IntProperty(name="Superhive file")
    order_item_id: IntProperty(name="Superhive purchase")
    size_text: StringProperty(name="Size", description="Size given by Superhive")
    size_mb: FloatProperty(name="Size (MB)")
    version_title: StringProperty(name="Superhive version")
    blender_min: StringProperty(name="Blender min (Superhive)")
    blender_range: StringProperty(name="Blender")
    # Hub files of the line, for the Type menu (one path per line).
    paths: StringProperty(name="Hub files")
    install_kind: StringProperty(name="Installed as", description="extension or legacy")
    install_dir: StringProperty(name="Installed folder")
    hub_folder: StringProperty(name="Hub folder", description="Folder inside the hub")
    # Blocked only by its author's maximum Blender version / running past it.
    can_try: BoolProperty(name="Can be tried anyway")
    on_trial: BoolProperty(name="On trial")
    # Installed from extensions.blender.org: Blender updates it.
    official: BoolProperty(name="Blender Extensions")
    # Whole product folder of the hub file (all its files), in MB.
    product_size_mb: FloatProperty(name="Product size (MB)")
    product_files: IntProperty(name="Files in the product folder")
    files_known: IntProperty(name="Superhive files")
    files_to_get: IntProperty(name="Superhive files not downloaded")
    # From the Superhive product page, read on demand.
    last_update: StringProperty(name="Last update")
    no_longer_sold: BoolProperty(name="No longer sold")

    def category_list(self) -> list[str]:
        return [name for name in self.categories.split(CATEGORY_SEPARATOR) if name]


class ADDONRING_PG_version(bpy.types.PropertyGroup):
    """One hub archive of a plugin, in the "Versions" section."""

    owner_key: StringProperty(name="Plugin key", description="Key of the row it belongs to")
    hub_file: StringProperty(name="Hub file")
    version: StringProperty(name="Version")
    blender_range: StringProperty(name="Blender")
    platforms: StringProperty(name="Platforms")
    size_mb: FloatProperty(name="Size (MB)")
    package: StringProperty(name="Package", description="extension or legacy")
    module: StringProperty(name="Module", description="Id or folder name once installed")
    has_compiled: BoolProperty(name="Compiled code or wheels")
    problem: StringProperty(name="Problem", description="Does not fit this Blender or platform")
    issue: StringProperty(name="Issue", description="Why it cannot be installed from here")
    installed: BoolProperty(name="Installed version")


class ADDONRING_PG_category(bpy.types.PropertyGroup):
    name: StringProperty(name="Category")
    icon: StringProperty(name="Icon", default='NONE')


def _category_enum_items(self, context):
    return _keep("categories", [(ALL_CATEGORIES, "All categories", "Show every line", 'NONE', 0)]
                 + [(item.name, item.name, "", item.icon, number)
                    for number, item in enumerate(self.categories, 1)])


def _type_filter_items(self, context):
    return _keep("types", [(FILTER_ALL, "All types", "Show every type")] + [
        (value, name, "") for value, name in item_types.all_types(
            [label.name for label in self.labels])])


class ADDONRING_PG_repository(bpy.types.PropertyGroup):
    """One line of the "Repositories" menu."""

    key: StringProperty(name="Key")
    name: StringProperty(name="Repository")
    count: IntProperty(name="Plugins")
    shown: BoolProperty(name="Shown")


class ADDONRING_PG_file(bpy.types.PropertyGroup):
    """One Superhive file in the "Download files..." dialog."""

    selected: BoolProperty(name="Download", default=False, description="Download this file")
    filename: StringProperty(name="File")
    size_text: StringProperty(name="Size", description="Size given by Superhive")
    # Bytes as a float: an IntProperty stops at 2 GB.
    size: FloatProperty(name="Size in bytes")
    file_id: IntProperty(name="File id")
    order_item_id: IntProperty(name="Order item id")
    kind: StringProperty(name="Kind")


class ADDONRING_PG_state(bpy.types.PropertyGroup):
    """Everything the "AddonRing" panel displays."""

    rows: CollectionProperty(type=ADDONRING_PG_row)
    active_row: IntProperty(name="Active row")
    # Highlighted line of the "Update All" window: nothing depends on it.
    update_active: IntProperty(name="Active update")
    versions: CollectionProperty(type=ADDONRING_PG_version)
    categories: CollectionProperty(type=ADDONRING_PG_category)
    # The user's own types.
    labels: CollectionProperty(type=ADDONRING_PG_category)
    repositories: CollectionProperty(type=ADDONRING_PG_repository)
    search: StringProperty(name="Search", options={'TEXTEDIT_UPDATE'},
                           description="Show the lines holding these words")
    category_filter: EnumProperty(name="Category", items=_category_enum_items)
    type_filter: EnumProperty(name="Type", items=_type_filter_items)
    show_ignored: BoolProperty(name="Show ignored", default=False,
                               description="Show only the ignored lines. Untick it to go back "
                                           "to all the others")
    only_updates: BoolProperty(name="Show updates", default=False,
                               description="Show only the installed plugins that have an update "
                                           "waiting. Click again to see everything")
    new_category: StringProperty(name="New category",
                                 description="Name of a category to add to the list")
    checked: BoolProperty(name="Checked", default=False)
    rows_format: IntProperty(name="Rows format", default=0)
    status: StringProperty(name="Status")
    # True when status is a problem to show in the panel, not counters.
    status_warning: BoolProperty(name="Status is a warning", default=False)
    releases_checked: BoolProperty(name="Blender releases checked", default=False)
    minor_update: StringProperty(name="Minor update")
    major_update: StringProperty(name="Major update")
    release_status: StringProperty(name="Release status")
    launcher_icon: EnumProperty(name="Launcher icon", items=launcher_icons.enum_items,
                                description="Icon of the .desktop launcher created with "
                                            "the new Blender")
    # Refresh and downloads: progress of the running step, then its result.
    sync_running: BoolProperty(name="Running", default=False)
    sync_progress: StringProperty(name="Progress")
    sync_factor: FloatProperty(name="Progress", min=0.0, max=1.0)
    sync_message: StringProperty(name="Last result")
    sync_message_warning: BoolProperty(name="Last result is a problem", default=False)
    # Files of the "Download files..." dialog of the selected product.
    manual_files: CollectionProperty(type=ADDONRING_PG_file)
    manual_active: IntProperty(name="Active file")

    def is_ready(self) -> bool:
        """True when the rows come from a reading made by this version."""
        return self.checked and self.rows_format == ROWS_FORMAT

    def versions_of(self, key: str) -> list:
        return [version for version in self.versions if version.owner_key == key]

    def updates(self) -> list:
        """Installed plugins with an update to do, from the sources that are shown."""
        shown = {item.key for item in self.repositories if item.shown}
        return [row for row in self.rows if not row.child and not row.ignored
                and row.action == "update" and row.source in shown]

    def head_of(self, row):
        """The line a version belongs to (itself for a line)."""
        return next((head for head in self.rows if head.key == row.group), row)

    def active_item(self):
        """Selected row of the hub content list, or None."""
        if 0 <= self.active_row < len(self.rows):
            return self.rows[self.active_row]
        return None


CLASSES = (ADDONRING_PG_row, ADDONRING_PG_version, ADDONRING_PG_category,
           ADDONRING_PG_repository, ADDONRING_PG_file, ADDONRING_PG_state)


def category_icon(state, categories: list[str]) -> str:
    """Icon of the first category that has one, in the order of the user's list;
    'NONE' without any. One is enough: the list must stay narrow."""
    return next((category.icon for category in state.categories
                 if category.name in categories and category.icon != 'NONE'), 'NONE')


def get_state(context):
    """Panel state of the current window manager."""
    return getattr(context.window_manager, WINDOW_MANAGER_ATTRIBUTE)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    setattr(bpy.types.WindowManager, WINDOW_MANAGER_ATTRIBUTE,
            PointerProperty(type=ADDONRING_PG_state))


def unregister():
    delattr(bpy.types.WindowManager, WINDOW_MANAGER_ATTRIBUTE)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
