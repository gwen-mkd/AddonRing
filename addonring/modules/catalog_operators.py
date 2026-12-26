# Buttons that save the user's choices to the hub's catalog.json: tag a plugin with
# categories, add or delete a category (the types are in row_operators). Each one
# re-reads the catalog from disk just before writing, then refreshes the list.
import time

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from . import category_icons, hub_catalog
from .operators import hub_directory, run_check
from .properties import ALL_CATEGORIES, get_state


def write_catalog(context, change) -> str:
    """Load catalog.json, apply change(catalog), save it, refresh the panel.

    Returns an error message, or "" on success.
    """
    hub = hub_directory(context)
    if not hub.is_dir():
        return f"Hub folder not found: {hub}"
    catalog = hub_catalog.load_catalog(hub)
    change(catalog)
    try:
        hub_catalog.backup_before_labels(hub, time.strftime("%Y%m%d-%H%M%S"))
        hub_catalog.save_catalog(hub, catalog)
    except hub_catalog.CatalogError as error:
        return str(error)
    run_check(context)
    return ""


def edit_catalog(operator, context, change) -> set[str]:
    """write_catalog() for an operator: errors go to the operator report."""
    error = write_catalog(context, change)
    if error:
        operator.report({'ERROR'}, error)
        return {'CANCELLED'}
    return {'FINISHED'}


def show_error(context, message: str) -> None:
    # A property setter has no operator report: show a small popup instead.
    def draw(menu, _context):
        menu.layout.label(text=message)
    context.window_manager.popup_menu(draw, title="AddonRing", icon='ERROR')


class ADDONRING_OT_toggle_category(bpy.types.Operator):
    """Add this category to the selected plugin, or remove it"""

    bl_idname = "addonring.toggle_category"
    bl_label = "Toggle category"

    plugin_id: StringProperty()
    category: StringProperty()

    def execute(self, context):
        return edit_catalog(self, context, lambda catalog: hub_catalog.toggle_category(
            catalog, self.plugin_id, self.category))


class ADDONRING_OT_add_category(bpy.types.Operator):
    """Add the typed name to the list of categories"""

    bl_idname = "addonring.add_category"
    bl_label = "Add"

    def execute(self, context):
        state = get_state(context)
        name = state.new_category.strip()
        if not name:
            self.report({'WARNING'}, "Type a category name first")
            return {'CANCELLED'}
        added = []
        result = edit_catalog(self, context, lambda catalog: added.append(
            hub_catalog.add_category(catalog, name)))
        if result == {'FINISHED'} and not added[0]:
            self.report({'WARNING'}, f"Category '{name}' already exists")
            return {'CANCELLED'}
        if result == {'FINISHED'}:
            state.new_category = ""
        return result


class ADDONRING_OT_remove_category(bpy.types.Operator):
    """Delete this category from the list and from every plugin that has it"""

    bl_idname = "addonring.remove_category"
    bl_label = "Delete category"
    bl_options = {'REGISTER', 'INTERNAL'}

    category: StringProperty()

    def invoke(self, context, event):
        # Deleting untags plugins too: say how many before doing it.
        count = hub_catalog.category_use_count(
            hub_catalog.load_catalog(hub_directory(context)), self.category)
        return context.window_manager.invoke_confirm(
            self, event, title="Delete category?", confirm_text="Delete", icon='WARNING',
            message=f"Delete category '{self.category}'? "
                    f"It will be removed from {count} plugin(s).")

    def execute(self, context):
        state = get_state(context)
        # The filter would point to a category that no longer exists.
        if state.category_filter == self.category:
            state.category_filter = ALL_CATEGORIES
        removed = []
        result = edit_catalog(self, context, lambda catalog: removed.append(
            hub_catalog.remove_category(catalog, self.category)))
        if result == {'FINISHED'}:
            self.report({'INFO'}, f"Category '{self.category}' deleted "
                                  f"({removed[0]} plugin(s) untagged)")
        return result


def _first_page(self, context):
    self.page = "1"


class ADDONRING_OT_edit_category(bpy.types.Operator):
    """Rename this category or choose its icon. Its plugins stay in it"""

    bl_idname = "addonring.edit_category"
    bl_label = "Edit category"
    bl_options = {'INTERNAL'}

    category: StringProperty(options={'HIDDEN'})
    name: StringProperty(name="Name")
    icon: EnumProperty(name="Icon", items=category_icons.items())
    search: StringProperty(name="Search", options={'TEXTEDIT_UPDATE'}, update=_first_page,
                           description="Look among all the icons of Blender, by English name")
    every_icon: BoolProperty(name="All icons", update=_first_page,
                             description="Show every icon of Blender, page by page, instead "
                                         "of the usual ones")
    page: EnumProperty(name="Page", items=[
        (str(number), str(number), f"Page {number} of the icons") for number in range(
            1, category_icons.page_count(category_icons.shown("", True)) + 1)])

    def invoke(self, context, event):
        self.name = self.category
        self.search, self.every_icon = "", False
        self.icon = next((item.icon for item in get_state(context).categories
                          if item.name == self.category), category_icons.NONE)
        return context.window_manager.invoke_props_dialog(self, width=400, title="Edit category",
                                                          confirm_text="Save")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        row = layout.row()
        row.label(text="Icon")
        row.label(text="", icon=self.icon)
        row.prop_enum(self, "icon", category_icons.NONE, text="No icon")
        row = layout.split(factor=0.7, align=True)
        row.prop(self, "search", text="", icon='VIEWZOOM')
        row.prop(self, "every_icon", toggle=True)
        names = category_icons.shown(self.search, self.every_icon)
        pages = category_icons.page_count(names)
        page = min(int(self.page), pages)
        if not names:
            layout.label(text="No icon with this name")
        grid = layout.grid_flow(row_major=True, columns=category_icons.COLUMNS,
                                even_columns=True, align=True)
        start = (page - 1) * category_icons.PER_PAGE
        for name in names[start:start + category_icons.PER_PAGE]:
            grid.prop_enum(self, "icon", name, text="")
        if pages > 1:
            row = layout.row(align=True)
            row.label(text="Page")
            for number in range(1, pages + 1):
                row.prop_enum(self, "page", str(number))

    def execute(self, context):
        renamed = []

        def change(catalog):
            renamed.append(hub_catalog.rename_category(catalog, self.category, self.name))
            if renamed[0]:
                catalog["category_icons"][self.name.strip()] = (
                    "" if self.icon == category_icons.NONE else self.icon)
        result = edit_catalog(self, context, change)
        if result == {'FINISHED'} and not renamed[0]:
            self.report({'WARNING'}, "This name is empty or already used: nothing was changed")
            return {'CANCELLED'}
        return result


class ADDONRING_OT_manage_categories(bpy.types.Operator):
    """Manage your categories: add, rename or delete them, and choose their icons"""

    bl_idname = "addonring.manage_categories"
    bl_label = "Manage categories"
    bl_options = {'INTERNAL'}

    def invoke(self, context, event):
        return context.window_manager.invoke_popup(self, width=260)

    def draw(self, context):
        layout = self.layout
        state = get_state(context)
        layout.label(text="Categories")
        column = layout.column(align=True)
        for category in state.categories:
            row = column.row(align=True)
            # An empty square keeps the names aligned.
            row.label(text=category.name, icon='BLANK1' if category.icon == category_icons.NONE
                      else category.icon)
            row.operator(ADDONRING_OT_edit_category.bl_idname, text="",
                         icon='GREASEPENCIL').category = category.name
            row.operator(ADDONRING_OT_remove_category.bl_idname, text="",
                         icon='TRASH').category = category.name
        row = layout.row(align=True)
        row.prop(state, "new_category", text="")
        row.operator(ADDONRING_OT_add_category.bl_idname, icon='ADD')

    def execute(self, context):
        return {'FINISHED'}


CLASSES = (ADDONRING_OT_toggle_category, ADDONRING_OT_add_category,
           ADDONRING_OT_remove_category, ADDONRING_OT_edit_category,
           ADDONRING_OT_manage_categories)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
