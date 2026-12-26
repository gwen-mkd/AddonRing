# "Import from Clean Panels": optional, on a click, one way, with
# a preview. The button only shows when Clean Panels is installed; without it
# the categories work exactly the same.
# "Create Clean Panels file" is the other way: it writes a new file that the
# user imports there. Clean Panels is never modified nor called.
from pathlib import Path

import addon_utils
import bpy
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, StringProperty

from . import category_icons, clean_panels, hub_list, repositories, worker
from .catalog_operators import edit_catalog
from .operators import hub_directory
from .properties import get_state
from .version_compare import STATE_INCOMPATIBLE, STATE_OLD_COPY

ADDON_ID = "cleanpanels"
KEEP_OUT = "KEEP_OUT"
NEW = "NEW:"
_items: dict[str, list] = {}


def is_available(context) -> bool:
    """Clean Panels is enabled in this Blender."""
    return any(name.rpartition(".")[2].lower() == ADDON_ID
               for name in context.preferences.addons.keys())


def _category_items(self, context):
    categories = get_state(context).categories
    items = [(KEEP_OUT, "Do not import", "Leave this group out", 'NONE', 0)]
    items += [(category.name, category.name, "", category.icon, number)
              for number, category in enumerate(categories, 1)]
    if self.name.lower() not in (category.name.lower() for category in categories):
        items.append((NEW + self.name, f"New category: {self.name}", "", 'NONE', len(items)))
    # Kept referenced for Blender (dynamic enum).
    _items[self.name] = items
    return items


class ADDONRING_PG_group(bpy.types.PropertyGroup):
    """One group of Clean Panels and the category it goes to."""

    name: StringProperty()
    icon: StringProperty()
    category: EnumProperty(name="Category", items=_category_items)


class ADDONRING_PG_group_plugin(bpy.types.PropertyGroup):
    name: StringProperty()
    group: StringProperty()
    plugin_id: StringProperty()
    current: StringProperty()
    selected: BoolProperty(name="Import", default=True)


def _installed(context) -> list[dict]:
    state = get_state(context)
    shown = {item.key for item in state.repositories if item.shown}
    return [{"id": row.plugin_id, "name": row.name, "categories": row.category_list(),
             "ignored": row.ignored, "hidden": row.ignored or row.source not in shown,
             "fits": row.state != STATE_INCOMPATIBLE,
             "update": row.action == hub_list.ACTION_UPDATE,
             "folder": (row.plugin_id if row.source == repositories.BUILT_IN
                        else Path(row.install_dir).name)}
            for row in state.rows if row.install_kind and not row.child
            and row.state != STATE_OLD_COPY]


def _with_state(context) -> list[dict]:
    """The installed plugins, without Clean Panels itself. "loaded": running in this
    Blender, True too for what is not an add-on (a theme is never "turned off")."""
    addons = {module.__name__.rpartition(".")[2]: module.__name__
              for module in addon_utils.modules()}
    return [{**plugin, "loaded": plugin["fits"] and (
                plugin["folder"] not in addons or addon_utils.check(addons[plugin["folder"]])[1])}
            for plugin in _installed(context) if plugin["id"].lower() != ADDON_ID]


def _with_a_tab() -> set[str]:
    """Folder names of the plugins that have a tab in the 3D View sidebar."""
    modules, classes = set(), [bpy.types.Panel]
    while classes:
        cls = classes.pop()
        classes += cls.__subclasses__()
        if (getattr(cls, "bl_space_type", "") == 'VIEW_3D'
                and getattr(cls, "bl_region_type", "") == 'UI'):
            modules.add(cls.__module__)
    return {name.rpartition(".")[2] for name in bpy.context.preferences.addons.keys()
            if any(module == name or module.startswith(name + ".") for module in modules)}


class ADDONRING_OT_import_clean_panels(bpy.types.Operator):
    """Reuse the groups you made in Clean Panels as categories. You see what will
    change before anything is saved. Clean Panels itself is never modified"""

    bl_idname = "addonring.import_clean_panels"
    bl_label = "Import from Clean Panels..."
    bl_options = {'INTERNAL'}

    groups: CollectionProperty(type=ADDONRING_PG_group)
    plugins: CollectionProperty(type=ADDONRING_PG_group_plugin)

    def invoke(self, context, event):
        state = get_state(context)
        try:
            groups, ids, icons = clean_panels.read_groups(Path(bpy.utils.user_resource('CONFIG')))
        except clean_panels.CleanPanelsError as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        self.groups.clear()
        self.plugins.clear()
        categories = [category.name for category in state.categories]
        found = clean_panels.match_plugins(groups, ids, _installed(context))
        for name in (name for name, _plugins in groups
                     if any(plugin["group"] == name for plugin in found)):
            line = self.groups.add()
            line.name, line.icon = name, category_icons.known(icons.get(name, ""))
            line.category = (clean_panels.similar_category(name, categories)
                             or NEW + name)
        for plugin in found:
            line = self.plugins.add()
            line.name, line.group = plugin["name"], plugin["group"]
            line.plugin_id = plugin["id"]
            line.current = ", ".join(plugin["categories"])
            # A plugin already sorted here keeps its categories by default.
            line.selected = bool(plugin["id"]) and not plugin["categories"]
        return context.window_manager.invoke_props_dialog(
            self, width=460, title="Import from Clean Panels", confirm_text="Import")

    def draw(self, context):
        layout = self.layout
        layout.label(text="Categories are only added. Clean Panels is not modified.",
                     icon='INFO')
        for group in self.groups:
            box = layout.box()
            row = box.row()
            row.label(text=group.name, icon=group.icon if group.icon != 'NONE' else 'GROUP')
            row.prop(group, "category", text="")
            column = box.column(align=True)
            column.active = group.category != KEEP_OUT
            for plugin in self.plugins:
                if plugin.group != group.name:
                    continue
                line = column.row()
                if not plugin.plugin_id:
                    line.label(text=f"{plugin.name}: not found here", icon='QUESTION')
                    continue
                line.prop(plugin, "selected", text=plugin.name)
                line.label(text=f"now: {plugin.current or 'no category'}")

    def execute(self, context):
        targets = {group.name: group.category.removeprefix(NEW) for group in self.groups
                   if group.category != KEEP_OUT}
        choices = [(plugin.plugin_id, targets[plugin.group]) for plugin in self.plugins
                   if plugin.selected and plugin.group in targets]
        icons = {targets[group.name]: group.icon for group in self.groups
                 if group.name in targets and group.icon not in ("", 'NONE')}
        if not choices and not icons:
            self.report({'INFO'}, "Nothing to import")
            return {'CANCELLED'}
        added = []
        result = edit_catalog(self, context, lambda catalog: added.append(
            clean_panels.apply_import(catalog, choices, icons)))
        if result == {'FINISHED'}:
            self.report({'INFO'}, f"{added[0]} plugin(s) sorted from Clean Panels")
        return result


class ADDONRING_OT_clean_panels_file(bpy.types.Operator):
    """Make a settings file for Clean Panels with the categories you made here, same
    names and same icons. You import it there yourself: Clean Panels is not modified"""

    bl_idname = "addonring.clean_panels_file"
    bl_label = "Create Clean Panels file..."
    bl_options = {'INTERNAL'}

    # One per line: the plugins that will not show, and why.
    without_tab: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        offered = [row.name for row in get_state(context).rows
                   if row.action == hub_list.ACTION_INSTALL and not (row.child or row.ignored)]
        self.without_tab = "\n".join(clean_panels.without_tab(
            _with_state(context), offered, "{}.{}".format(*bpy.app.version)))
        return context.window_manager.invoke_props_dialog(
            self, width=520, title="Create Clean Panels file",
            confirm_text="Choose where to save...")

    def draw(self, context):
        column = self.layout.column()
        for icon, text in (
                ('ERROR', "1. Save your Clean Panels settings first, to be able to go back:"),
                ('BLANK1', "    in its preferences, Config tab, click Export Config."),
                ('FILE_NEW', "2. Choose where to save the new file, made from AddonRing."),
                ('IMPORT', "3. In Clean Panels, Config tab, click Import Config and choose it.")):
            column.label(text=text, icon=icon)
        if self.without_tab:
            box = self.layout.box().column(align=True)
            box.label(text="In the file, but no tab to show for now:", icon='COLLECTION_COLOR_02')
            for line in self.without_tab.split("\n"):
                box.label(text=line, icon='BLANK1')

    def execute(self, context):
        bpy.ops.addonring.clean_panels_save('INVOKE_DEFAULT')
        return {'FINISHED'}


def _save(operator, context, filepath: str, replace: bool) -> set:
    state, tabs = get_state(context), _with_a_tab()
    # Not running: its tab is unknown, and it must be there when it comes back.
    plugins = [{**plugin, "has_tab": plugin["folder"] in tabs or not plugin["loaded"]}
               for plugin in _with_state(context)]
    try:
        data, left_out = clean_panels.with_hub_categories(
            clean_panels.read_settings(Path(bpy.utils.user_resource('CONFIG'))),
            [category.name for category in state.categories],
            {category.name: category.icon for category in state.categories
             if category.icon != 'NONE'}, plugins)
        path = clean_panels.output_path(Path(bpy.path.abspath(filepath)))
        if clean_panels.must_ask(path) and not replace:
            # The message of an earlier file would look like this one was made. Not in a
            # cancel(): Blender 5.2 crashes when it quits with this window open.
            worker.set_message(state, "", False)
            bpy.ops.addonring.clean_panels_replace('INVOKE_DEFAULT', filepath=str(path))
            return {'FINISHED'}
        clean_panels.write_file(path, data)
    except clean_panels.CleanPanelsError as error:
        # Also in the panel: the red line of Blender goes after a few seconds.
        worker.set_message(state, str(error), True)
        operator.report({'ERROR'}, str(error))
        return {'CANCELLED'}
    message = f"File created. Now in Clean Panels: Import Config, and choose {path}"
    worker.set_message(state, message, False)
    if left_out:
        message += f". Without a tab, left out: {', '.join(left_out)}"
    operator.report({'INFO'}, message)
    return {'FINISHED'}


class ADDONRING_OT_clean_panels_save(bpy.types.Operator):
    """Save the file for Clean Panels here"""

    bl_idname = "addonring.clean_panels_save"
    bl_label = "Save for Clean Panels"
    bl_options = {'INTERNAL'}

    filepath: StringProperty(subtype='FILE_PATH')
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})
    # Blender only turns the name red when the file exists: see _save.
    check_existing: BoolProperty(default=True, options={'HIDDEN'})

    def invoke(self, context, event):
        # One per Blender: each has its own Clean Panels settings.
        major, minor, _patch = bpy.app.version
        self.filepath = str(hub_directory(context)
                            / f"clean-panels-{major}.{minor}{clean_panels.OUTPUT_END}")
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        return _save(self, context, self.filepath, replace=False)


class ADDONRING_OT_clean_panels_replace(bpy.types.Operator):
    """Replace this file"""

    bl_idname = "addonring.clean_panels_replace"
    bl_label = "Replace"
    bl_options = {'INTERNAL'}

    filepath: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(
            self, width=460, title="Replace this file?", confirm_text="Replace",
            cancel_default=True)

    def draw(self, context):
        path, column = Path(self.filepath), self.layout.column()
        column.label(text=path.name, icon='FILE')
        column.label(text=str(path.parent), icon='FILE_FOLDER')
        column.label(text="It may be your Clean Panels backup. What is in it now will be lost.",
                     icon='ERROR')

    def execute(self, context):
        return _save(self, context, self.filepath, replace=True)


CLASSES = (ADDONRING_PG_group, ADDONRING_PG_group_plugin, ADDONRING_OT_import_clean_panels,
           ADDONRING_OT_clean_panels_file, ADDONRING_OT_clean_panels_save,
           ADDONRING_OT_clean_panels_replace)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
