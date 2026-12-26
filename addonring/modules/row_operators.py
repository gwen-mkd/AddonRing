# Type menu of a line: Plugin, Assets..., a label of the user's
# own, and Ignore / Stop ignoring, which keeps the type. Saved in catalog.json,
# no file of the hub is touched.
from pathlib import Path

import bpy
from bpy.props import StringProperty

from . import item_types
from .catalog_operators import edit_catalog, show_error, write_catalog
from .preferences import get_preferences
from .properties import NEW_LABEL, TOGGLE_IGNORED, get_state

LABEL_LENGTH = 30


def _row(context, key: str):
    return next((row for row in get_state(context).rows if row.key == key), None)


def _arguments(row) -> dict:
    """What the change needs, read now: the list is rebuilt after it."""
    return {"key": row.plugin_id, "slug": row.slug, "whole_product": row.whole_product,
            "paths": [path for path in row.paths.split("\n") if path]}


def type_chosen(key: str, new_type: str) -> None:
    """Called by a timer just after the menu closes (see properties._set_type)."""
    context = bpy.context
    row = _row(context, key)
    window = context.window or next(iter(context.window_manager.windows), None)
    if row is None or window is None:
        return
    with context.temp_override(window=window):
        if new_type == NEW_LABEL:
            bpy.ops.addonring.new_label('INVOKE_DEFAULT', key=key)
            return
        arguments, ignored = _arguments(row), row.ignored

        def change(catalog):
            if new_type == TOGGLE_IGNORED:
                item_types.set_ignored(catalog, not ignored, **arguments)
            else:
                item_types.set_type(catalog, new_type, **arguments)
        error = write_catalog(bpy.context, change)
        if error:
            show_error(bpy.context, error)
        for area in window.screen.areas:
            area.tag_redraw()


class ADDONRING_OT_toggle_ignored(bpy.types.Operator):
    """Same as in the Type menu, in sight."""

    bl_idname = "addonring.toggle_ignored"
    bl_label = "Ignore"
    bl_options = {'INTERNAL'}

    key: StringProperty()

    @classmethod
    def description(cls, context, properties):
        row = _row(context, properties.key)
        if row is not None and row.ignored:
            return "Show this line with the others again. Its type is kept"
        return ("Hide this line and stop reading it on Superhive. Its type and its categories "
                "are kept. \"Show ignored\" lists the ignored lines")

    def execute(self, context):
        type_chosen(self.key, TOGGLE_IGNORED)
        return {'FINISHED'}


class ADDONRING_OT_new_label(bpy.types.Operator):
    """Create a type of your own and give it to this line: download only"""

    bl_idname = "addonring.new_label"
    bl_label = "New label"
    bl_options = {'INTERNAL'}

    key: StringProperty()
    name: StringProperty(name="Label", maxlen=LABEL_LENGTH)

    def invoke(self, context, event):
        self.name = ""
        return context.window_manager.invoke_props_dialog(self, width=300, title="New label",
                                                          confirm_text="Create")

    def draw(self, context):
        self.layout.activate_init = True
        self.layout.prop(self, "name")

    def execute(self, context):
        row = _row(context, self.key)
        if row is None or not self.name.strip():
            self.report({'WARNING'}, "Type a name first")
            return {'CANCELLED'}
        arguments = _arguments(row)
        return edit_catalog(self, context, lambda catalog: item_types.set_type(
            catalog, item_types.add_label(catalog, self.name), **arguments))


class ADDONRING_OT_choose_version(bpy.types.Operator):
    """This product holds several plugins: show them to choose one"""

    bl_idname = "addonring.choose_version"
    bl_label = "Choose..."
    bl_options = {'INTERNAL'}

    key: StringProperty()

    def execute(self, context):
        row = _row(context, self.key)
        if row is not None:
            row.expanded = not row.expanded
        return {'FINISHED'}


def row_folder(context, row) -> Path | None:
    """What the folder button of a line opens: the product in the
    hub (a full path when it is a course, kept elsewhere), or, on the installed
    version, the plugin inside Blender."""
    if row.child:
        return Path(row.install_dir) if row.install_dir else None
    if not row.hub_folder:
        return None
    return Path(bpy.path.abspath(get_preferences(context).hub_directory)) / row.hub_folder


class ADDONRING_OT_open_folder(bpy.types.Operator):
    """Open this folder in your file manager"""

    bl_idname = "addonring.open_folder"
    bl_label = "Open folder"
    bl_options = {'INTERNAL'}

    key: StringProperty()

    @classmethod
    def description(cls, context, properties):
        row = _row(context, properties.key)
        folder = row_folder(context, row) if row else None
        if folder is None:
            return "Nothing of this product is downloaded"
        what = ("the folder where Blender installed this plugin" if row.child
                else f"the folder of {row.name}")
        return f"Open {what}:\n{folder}"

    def execute(self, context):
        row = _row(context, self.key)
        folder = row_folder(context, row) if row else None
        if folder is None or not folder.is_dir():
            self.report({'WARNING'}, "This folder is not there any more, press Refresh")
            return {'CANCELLED'}
        return bpy.ops.wm.path_open(filepath=str(folder))


CLASSES = (ADDONRING_OT_toggle_ignored, ADDONRING_OT_new_label, ADDONRING_OT_choose_version,
           ADDONRING_OT_open_folder)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
