# The filters above the list, and their "Repositories" menu: one box per repository of
# Blender, to give a category to plugins that are not from the hub. The boxes are
# saved in catalog.json and only filter the list, see repositories.py.
import bpy
from bpy.props import StringProperty

from . import hub_catalog, hub_list, list_filter, repositories, text_fit
from .catalog_operators import edit_catalog
from .properties import get_state

# What stays for the search beside the two buttons, at least.
SEARCH_ROOM = "The name of a plugin"


class ADDONRING_OT_toggle_repository(bpy.types.Operator):
    """Show or hide the plugins of this repository in the list of AddonRing. Nothing
    changes in Blender"""

    bl_idname = "addonring.toggle_repository"
    bl_label = "Show or hide"
    bl_options = {'INTERNAL'}

    key: StringProperty()

    def execute(self, context):
        return edit_catalog(self, context, lambda catalog: hub_catalog.toggle_repository(
            catalog, self.key))


class ADDONRING_OT_manage_repositories(bpy.types.Operator):
    """Open the preferences of Blender on Get Extensions. Its Repositories menu, at the top
    right, adds or removes a repository. Then click Refresh here"""

    # Blender already does it: AddonRing only opens the right page.
    bl_idname = "addonring.manage_repositories"
    bl_label = "Manage repositories..."
    bl_options = {'INTERNAL'}

    def execute(self, context):
        return bpy.ops.screen.userpref_show('INVOKE_DEFAULT', section='EXTENSIONS')


class ADDONRING_PT_repositories(bpy.types.Panel):
    bl_label = "Repositories"
    bl_idname = "ADDONRING_PT_repositories"
    bl_description = "Choose which plugins are in the list: the hub, or a repository of Blender"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    # Only opened by its button.
    bl_options = {'INSTANCED'}
    bl_ui_units_x = 13

    def draw(self, context):
        self.layout.label(text="Show the plugins of")
        column = self.layout.column(align=True)
        for item in get_state(context).repositories:
            row = column.row(align=True)
            row.alignment = 'LEFT'
            row.operator(ADDONRING_OT_toggle_repository.bl_idname, emboss=False,
                         text=f"{item.name} ({item.count})",
                         icon='CHECKBOX_HLT' if item.shown else 'CHECKBOX_DEHLT'
                         ).key = item.key
        self.layout.operator(ADDONRING_OT_manage_repositories.bl_idname, icon='PREFERENCES')


def draw_button(row, layout, state, narrow: bool) -> None:
    """The button in the row of filters; only its icon in a narrow panel."""
    row.popover(ADDONRING_PT_repositories.bl_idname, icon='FILTER',
                text="" if narrow else "Repositories")
    hidden = {item.key for item in state.repositories if not item.shown}
    found = sum(1 for item in state.rows if not item.child and item.source in hidden
                and state.search.strip().lower() in item.name.lower())
    if state.search.strip() and found:
        # A plugin must not look missing when only its box is not ticked.
        layout.label(text=f"{found} more in Repositories", icon='FILTER')
    if repositories.HUB not in hidden:
        return
    # An update must not wait unseen.
    updates = sum(1 for item in state.rows if item.source == repositories.HUB
                  and item.action == hub_list.ACTION_UPDATE and not item.ignored)
    layout.label(text=f"AddonRing not ticked: {updates} update(s). See Repositories",
                 icon='COLLECTION_COLOR_02')


def shown_keys(state) -> set[str]:
    """Keys of the lines that pass every filter, without the versions under them."""
    sources = {item.key for item in state.repositories if item.shown}
    return {row.key for row in state.rows if not row.child and list_filter.is_visible(
        row.item_type, row.ignored, row.category_list(),
        f"{row.name} {row.title} {row.filename}", state.type_filter, state.category_filter,
        state.show_ignored, state.search, row.source in sources, state.only_updates,
        row.action == hub_list.ACTION_UPDATE)}


def _draw_updates(layout, state, show: str, icons: bool) -> None:
    updates = bool(state.updates())
    layout.prop(state, "only_updates", toggle=True, text=show,
                icon='SORT_ASC' if icons else 'NONE')
    # For the ticked repositories, whatever the other filters.
    button = layout.row(align=True)
    if icons:
        # Just as wide as its words: the rest is for the search.
        button.alignment = 'RIGHT'
    button.enabled = updates and not state.sync_running
    button.operator("addonring.update_all", icon='IMPORT' if icons else 'NONE')


def draw_filters(layout, context, state, narrow: bool) -> None:
    """Search, Show updates, Update All, type, category, ignored lines, repositories."""
    updates = len(state.updates())
    show = f"Show updates ({updates})"
    row = layout.row(align=True)
    row.prop(state, "search", text="", icon='VIEWZOOM')
    # Both words must be read in full: else they have a line of their own.
    if text_fit.fits(context, SEARCH_ROOM, show, "Update All"):
        buttons = row.row(align=True)
        buttons.alignment = 'RIGHT'
        _draw_updates(buttons, state, show, True)
    else:
        _draw_updates(layout.row(align=True), state, show,
                      False)
    row = layout.row(align=True)
    row.prop(state, "type_filter", text="")
    row.prop(state, "category_filter", text="")
    row.prop(state, "show_ignored", toggle=False)
    draw_button(row, layout, state, narrow)
    if state.only_updates and not shown_keys(state):
        # An empty list must say why.
        layout.label(text="No update with these filters" if updates else "No update to do",
                     icon='INFO')


CLASSES = (ADDONRING_OT_toggle_repository, ADDONRING_OT_manage_repositories, ADDONRING_PT_repositories)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
