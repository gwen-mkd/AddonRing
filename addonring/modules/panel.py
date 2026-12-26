# N-panel of the extension (3D View sidebar, N key): one dedicated tab,
# shared rule. This file only draws; the work is done by the operators.
# One list, one action per line (window redesign, 25/12).
import time
from pathlib import Path

import bpy

from . import (blender_update_operators, clean_panels_operators, download_operators, hub_list,
               install_operators, item_types, refresh_operators, report, repositories,
               repository_menu, restart, row_operators, sync_plan,
               text_fit, trial_operators, update_operators, version_compare, worker)
from .catalog_operators import ADDONRING_OT_manage_categories, ADDONRING_OT_toggle_category
from .operators import (
    ADDONRING_OT_check_blender_updates,
    ADDONRING_OT_choose_hub_folder,
    ADDONRING_OT_hub_info,
)
from .preferences import ADDON_PACKAGE, get_preferences
from .properties import category_icon, get_state

TAB_NAME = "AddonRing"
CLEAN_PANELS_CLOSED = True

# Colour of a line, with Blender's coloured strip icons: green
# fine, orange update waiting, blue backup, purple updated by Blender, grey
# not installed or nothing to compare, red problem.
STATE_ICONS = {
    version_compare.STATE_UP_TO_DATE: 'STRIP_COLOR_04',
    hub_list.STATE_UPDATE: 'STRIP_COLOR_02',
    version_compare.STATE_BLENDER_EXTENSIONS: 'STRIP_COLOR_06',
    version_compare.STATE_INCOMPATIBLE: 'STRIP_COLOR_01',
    version_compare.STATE_ON_TRIAL: 'EXPERIMENTAL',
    version_compare.STATE_IGNORED: 'HIDE_ON',
    report.STATE_BACKUP: 'STRIP_COLOR_05',
}
OTHER_STATE_ICON = 'STRIP_COLOR_09'
# Said instead of a button when there is nothing to do.
STATE_TEXTS = {
    version_compare.STATE_UP_TO_DATE: "Up to date",
    version_compare.STATE_BLENDER_EXTENSIONS: "By Blender",
    version_compare.STATE_INCOMPATIBLE: "Incompatible",
    version_compare.STATE_ON_TRIAL: "On trial",
    version_compare.STATE_NOT_IN_HUB: "Not in hub",
    version_compare.STATE_OLD_COPY: "Old copy",
    version_compare.STATE_IGNORED: "Ignored",
    repositories.STATE_BUILT_IN: "Built-in",
    repositories.STATE_DEV: "Dev",
    repositories.STATE_INSTALLED: "Installed",
}

# Columns after the name: the longest usual text of each one, and the room for
# its margins, arrow or icon, in unscaled pixels. They are just wide enough, and
# the name takes the rest (25/12: a narrow panel must stay readable).
COLUMNS = (("Assets", 32), ("installed", 9), ("Superhive", 18), ("Incompatible", 46))
# Room of the folder icon, at the end of the last one.
FOLDER_WIDTH = 28
# Margins of the panel and scroll bar of the list.
AROUND = 72
# Below this width for the name, the type and the installed version go to
# "Selected item": five columns would only show one letter each.
MIN_NAME = 90
NARROW_FACTORS = (0.46, 0.19)
_known_factors: dict[tuple, tuple] = {}


def _factors(context) -> tuple:
    """Share of each column but the last: name, type, installed, available, or
    name and available in a narrow panel."""
    scale = context.preferences.system.ui_scale
    key = (context.region.width, scale, context.preferences.ui_styles[0].widget.points)
    if key not in _known_factors:
        total = context.region.width - AROUND * scale
        widths = [text_fit.width(context, text, margin) for text, margin in COLUMNS]
        name = total - sum(widths)
        _known_factors.clear()
        _known_factors[key] = (NARROW_FACTORS if name < MIN_NAME * scale else
                               tuple(size / total for size in (name, *widths[:-1])))
    return _known_factors[key]


def _is_narrow(context) -> bool:
    return _factors(context) == NARROW_FACTORS


def _columns(layout, factors):
    """Split a row into len(factors) + 1 columns."""
    columns = []
    remaining = layout
    used = 0.0
    for factor in factors:
        # Each split takes its share of what is left, hence the ratio.
        split = remaining.split(factor=factor / (1.0 - used), align=True)
        columns.append(split.row())
        remaining = split
        used += factor
    columns.append(remaining.row())
    return columns


class ADDONRING_UL_content(bpy.types.UIList):
    """Installed plugins, hub files and Superhive products, one line each,
    with the versions of a plugin under its arrow."""

    def draw_item(self, context, layout, data, item, icon, active_data,
                  active_property, index=0, flt_flag=0):
        factors = _factors(context)
        if _is_narrow(context):
            name, available, action = _columns(layout, factors)
        else:
            name, kind, installed, available, action = _columns(layout, factors)
            installed.label(text=item.installed_version)
            if not item.child:
                kind.prop(item, "type_choice", text="")
        if item.child:
            self.draw_child(name, available, item)
        else:
            self.draw_head(name, data, item, _is_narrow(context))
            available.label(text=item.available, icon='ERROR' if item.note else 'NONE')
        # The folder has the same place on every line, whatever is before it.
        cell = context.region.width * (1.0 - sum(factors))
        icon_width = FOLDER_WIDTH * context.preferences.system.ui_scale
        action = action.split(factor=max(0.4, 1.0 - icon_width / cell))
        self.draw_action(action.row(), data, item)
        self.draw_folder(action.row(), context, item)

    @staticmethod
    def draw_head(layout, state, item, narrow):
        row = layout.row(align=True)
        # An installed plugin always opens: its Uninstall is inside.
        if (item.children > (0 if item.install_kind else 1)
                or item.action == hub_list.ACTION_CHOOSE):
            row.prop(item, "expanded", text="", emboss=False,
                     icon='DISCLOSURE_TRI_DOWN' if item.expanded else 'DISCLOSURE_TRI_RIGHT')
        else:
            row.label(text="", icon='BLANK1')
        row.label(text="", icon=STATE_ICONS.get(item.state, OTHER_STATE_ICON))
        icon = category_icon(state, item.category_list())
        if narrow:
            # No room beside the name: the icon is in "Selected item" only.
            icon = 'NONE'
        elif icon == 'NONE' and any(category.icon != 'NONE' for category in state.categories):
            icon = 'BLANK1'  # The names stay aligned.
        row.label(text=item.name, icon=icon)

    @staticmethod
    def draw_child(name, available, item):
        name.label(text=f"      {item.name}", icon='BLANK1')
        available.alert = bool(item.problem)
        available.label(text=item.problem or item.available)

    @staticmethod
    def draw_action(layout, state, item):
        # The words of this column are centred like those of its buttons.
        def words(text, icon='NONE'):
            row = layout.row()
            row.alignment = 'CENTER'
            row.label(text=text, icon=icon)
        if item.ignored:
            words("Ignored")
        elif item.action == hub_list.ACTION_CHOOSE:
            layout.operator(row_operators.ADDONRING_OT_choose_version.bl_idname
                            ).key = item.key
        elif item.action == hub_list.ACTION_UNINSTALL:
            layout.operator(install_operators.ADDONRING_OT_uninstall.bl_idname, icon='TRASH'
                            ).key = item.group
        elif item.action == hub_list.ACTION_DOWNLOAD and not item.child:
            layout.operator(download_operators.ADDONRING_OT_download_files.bl_idname,
                            text="Download").slug = item.slug
        elif item.action:
            layout.active_default = item.action == hub_list.ACTION_UPDATE
            if not item.child and item.source != repositories.HUB:
                # Downloaded and installed by Blender.
                layout.operator(update_operators.ADDONRING_OT_update_from_repository.bl_idname
                                ).key = item.key
            elif item.hub_file:
                button = layout.operator(
                    install_operators.ADDONRING_OT_install_version.bl_idname,
                    text="Update" if item.action == hub_list.ACTION_UPDATE else "Install")
                button.key, button.hub_file = item.group, item.hub_file
            else:
                # Not on this disk yet: into the hub first.
                button = layout.operator(
                    download_operators.ADDONRING_OT_download_to_hub.bl_idname)
                button.key, button.file_id = item.key, item.file_id
        elif item.issue:
            words("By hand", 'INFO')
        elif not item.child:
            words(STATE_TEXTS.get(item.state, ""))

    @staticmethod
    def draw_folder(layout, context, item):
        """Small last column: always there, so that the buttons stay aligned."""
        if item.child and not item.install_dir:
            layout.label(text="", icon='BLANK1')
            return
        layout.enabled = row_operators.row_folder(context, item) is not None
        layout.operator(row_operators.ADDONRING_OT_open_folder.bl_idname, text="",
                        icon='FILE_FOLDER').key = item.key

    def filter_items(self, context, data, propname):
        rows = getattr(data, propname)
        shown = repository_menu.shown_keys(data)
        opened = {row.key for row in rows if row.expanded and row.key in shown}
        return [self.bitflag_filter_item if (
                    row.group in opened if row.child else row.key in shown) else 0
                for row in rows], []


def _draw_blender_line(layout, state):
    box = layout.box()
    row = box.row()
    row.label(text=f"Blender {bpy.app.version_string}", icon='BLENDER')
    if not state.releases_checked:
        row.label(text="Updates not checked yet")
    elif state.minor_update == state.major_update == "None":
        row.label(text="Up to date")
    else:
        row.label(text=f"Minor: {state.minor_update}")
        row.label(text=f"Major: {state.major_update}")
    row.operator(ADDONRING_OT_check_blender_updates.bl_idname, text="",
                 icon='FILE_REFRESH')
    if state.release_status:
        box.label(text=state.release_status, icon='ERROR')
    blender_update_operators.draw_update(box, state)


def _draw_restart(layout, context):
    """An advice, not an error: an orange icon and plain text, since
    Blender has no orange text. The reasons are in the tooltip of the button."""
    restarts = install_operators.restarts()
    if not restarts:
        return
    row = layout.box().row(align=True)
    column = row.column(align=True)
    column.scale_y = 0.8
    # "": the room of the button and of the frame.
    for number, line in enumerate(text_fit.lines(context, restart.message(restarts), "", "")):
        column.label(text=line, icon='BLANK1' if number else 'COLLECTION_COLOR_02')
    row.operator(install_operators.ADDONRING_OT_restart_info.bl_idname, text="", icon='INFO',
                 emboss=False)


def _draw_refresh(layout, state, hub):
    """Refresh, then its progress with Cancel, or its last result."""
    if state.sync_running:
        split = layout.split(factor=0.78, align=True)
        split.progress(factor=state.sync_factor, text=state.sync_progress)
        split.operator(worker.ADDONRING_OT_cancel.bl_idname)
        return
    row = layout.row(align=True)
    row.operator(refresh_operators.ADDONRING_OT_refresh.bl_idname, icon='FILE_REFRESH')
    row.operator("wm.path_open", text="Open hub folder",
                 icon='FILE_FOLDER').filepath = str(hub)
    row.operator(ADDONRING_OT_hub_info.bl_idname, text="", icon='INFO')


def _draw_missing_key(layout, context):
    """Until the key is there. Only Superhive needs it: the rest
    of the panel stays as usual."""
    if get_preferences(context).superhive_api_key.strip():
        return
    text, button = "No Superhive API key", "Open preferences"
    cells = (text_fit.side_by_side(layout, context, text, button)
             if text_fit.fits(context, text, button) else (layout, layout))
    cells[0].label(text=text, icon='ERROR')
    # Blender's own button: opens the settings of this add-on.
    cells[1].operator("preferences.addon_show", text=button,
                      icon='PREFERENCES').module = ADDON_PACKAGE


def _message_in_header(context, state) -> bool:
    """The last result is beside the title when it fits there in full. A
    problem is always in the panel, where nothing is cut."""
    return bool(state.sync_message) and not state.sync_message_warning and text_fit.fits(
        context, ADDONRING_PT_main.bl_label, state.sync_message)


def _draw_message(layout, context, state):
    if state.sync_running or not state.sync_message or _message_in_header(context, state):
        return
    column = layout.column(align=True)
    icon = 'ERROR' if state.sync_message_warning else 'INFO'
    for number, line in enumerate(text_fit.lines(context, state.sync_message)):
        column.label(text=line, icon='BLANK1' if number else icon)


class ADDONRING_PT_main(bpy.types.Panel):
    bl_label = "AddonRing"
    bl_idname = "ADDONRING_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = TAB_NAME

    def draw_header_preset(self, context):
        state = get_state(context)
        if not state.sync_running and _message_in_header(context, state):
            self.layout.label(text=state.sync_message, icon='INFO')

    def draw(self, context):
        layout = self.layout
        state = get_state(context)
        _draw_blender_line(layout, state)
        _draw_restart(layout, context)
        hub = Path(bpy.path.abspath(get_preferences(context).hub_directory))
        if not hub.is_dir():
            layout.label(text="Hub folder not found", icon='ERROR')
            layout.operator(ADDONRING_OT_choose_hub_folder.bl_idname, icon='FILEBROWSER')
        _draw_refresh(layout, state, hub)
        _draw_missing_key(layout, context)
        _draw_message(layout, context, state)
        if not state.is_ready():
            layout.label(text="Press Refresh to fill the list")
            return
        if state.status_warning:
            layout.label(text=state.status, icon='ERROR')
        repository_menu.draw_filters(layout, context, state, _is_narrow(context))
        if state.show_ignored:
            # Blender has no orange text: an orange icon says it. Not
            # the square, which means "update available".
            layout.label(text="Ignored lines only: untick Show ignored to go back",
                         icon='COLLECTION_COLOR_02')
        narrow = _is_narrow(context)
        header = _columns(layout.box(), _factors(context))
        titles = (("Name", "Available", "") if narrow
                  else ("Name", "Type", "Installed", "Available", ""))
        for column, title in zip(header, titles):
            column.label(text=title)
        layout.template_list("ADDONRING_UL_content", "", state, "rows",
                             state, "active_row", rows=14)
        _draw_sections(layout, context, state)


def _draw_categories(layout, state, item):
    row = layout.row()
    row.label(text="Categories")
    row.operator(ADDONRING_OT_manage_categories.bl_idname, text="", icon='PREFERENCES')
    grid = layout.grid_flow(columns=3, align=True)
    selected = item.category_list()
    for category in state.categories:
        button = grid.operator(ADDONRING_OT_toggle_category.bl_idname,
                               text=category.name, icon=category.icon,
                               depress=category.name in selected)
        button.plugin_id = item.plugin_id
        button.category = category.name


def _draw_selected_item(layout, context, state):
    item = state.active_item()
    if item is None:
        # The section stays, or it would seem lost.
        layout.label(text="Click a line of the list", icon='INFO')
        return
    head = state.head_of(item)
    if _is_narrow(context):
        row = layout.row()
        row.label(text=f"Installed: {head.installed_version}")
        row.prop(head, "type_choice", text="")
    _draw_file(layout, context, item, head)
    for problem in (item.note, item.problem, item.issue):
        if problem:
            layout.label(text=problem, icon='ERROR')
    _draw_superhive(layout, context, state, head)
    _draw_trial(layout, head)
    # Categories belong to installed plugins (catalog "plugins" section).
    if head.install_kind:
        _draw_categories(layout, state, head)


def _draw_sections(layout, context, state):
    """The two folding sections under the list. They are part of the main panel, not
    sub-panels: an add-on that filters the sidebar registers every sub-panel again, in
    alphabetical order, so they changed places or went missing."""
    header, body = layout.panel("ADDONRING_selected_item")
    header.label(text="Selected item")
    if body:
        _draw_selected_item(body, context, state)
    if not clean_panels_operators.is_available(context):
        return
    # Apart from the selected line: both buttons are about every
    # category. Closed at first, they are seldom used.
    header, body = layout.panel("ADDONRING_clean_panels", default_closed=CLEAN_PANELS_CLOSED)
    header.label(text="Clean Panels")
    if body:
        body.operator(
            clean_panels_operators.ADDONRING_OT_import_clean_panels.bl_idname, icon='IMPORT')
        body.operator(
            clean_panels_operators.ADDONRING_OT_clean_panels_file.bl_idname, icon='EXPORT')


def _draw_file(layout, context, item, head):
    """One line: the file, its folder in the hub, the versions of
    Blender. The last two go below when the panel is too narrow."""
    if item.hub_file:
        name, icon = (f"{item.hub_file.rpartition('/')[2]} ({report.format_size(item.size_mb)})",
                      'FILE_ARCHIVE')
    elif item.file_id:
        name, icon = f"{item.filename} ({item.size_text}), on Superhive", 'URL'
    else:
        name, icon = f"{head.name}: {item_types.type_name(head.item_type)}", 'FILE_ARCHIVE'
    details = []
    if head.product_files:
        details.append((f"{report.format_size(head.product_size_mb)}, {head.product_files} file(s)",
                        'FILE_FOLDER'))
    if item.blender_range:
        details.append((version_compare.short_blender_range(item.blender_range), 'BLENDER'))
    parts = [(name, icon), *details]
    if text_fit.fits(context, *(text for text, _icon in parts)):
        lines = [parts]
    else:
        lines = [parts[:1], details]
    for line in filter(None, lines):
        cells = text_fit.side_by_side(layout, context, *(text for text, _icon in line))
        for cell, (text, icon) in zip(cells, line):
            cell.label(text=text, icon=icon)


def _draw_superhive(layout, context, state, head):
    """Everything about the product on Superhive, once Refresh has read it."""
    if not head.files_known:
        _draw_files_line(layout, context, head)
        return
    date = head.last_update or ("unknown" if head.no_longer_sold else "not read yet")
    # The same word as the button of the whole list.
    text, word = f"Last update on Superhive: {date}", "Refresh"
    if not text_fit.fits(context, text, word):
        text = f"Last update: {date}"
    if not text_fit.fits(context, text, word):
        word = ""
    row = layout.row()
    row.label(text=text, icon='TIME')
    button = row.row()
    button.alignment = 'RIGHT'
    button.enabled = not state.sync_running
    button.operator(refresh_operators.ADDONRING_OT_refresh_product.bl_idname, text=word,
                    icon='FILE_REFRESH').slug = head.slug
    for note in sync_plan.update_notes(head.last_update, head.no_longer_sold,
                                       time.strftime("%Y-%m-%d")):
        row = layout.row()
        row.alert = True
        row.label(text=note, icon='CANCEL' if head.no_longer_sold else 'ERROR')
    _draw_files_line(layout, context, head)


def _draw_files_line(layout, context, head):
    """Download files, when Superhive has some, and Ignore, always at the same place."""
    ignore = "Stop ignoring" if head.ignored else "Ignore"
    # The label says what the button is for; its tooltip tells the rest.
    button = f"Download files... ({head.files_to_get})"
    text = "All files from Superhive (assets, docs, older versions)"
    if not text_fit.fits(context, text, button, ignore):
        text = "All files from Superhive"
    if text_fit.fits(context, text, button, ignore):
        cells = text_fit.side_by_side(layout, context, text, button, ignore)
    else:
        # Too narrow: the buttons go below.
        row = layout.row() if head.files_known else None
        cells = (row, *text_fit.side_by_side(layout, context, button, ignore))
    if head.files_known:
        cells[0].label(text=text, icon='URL')
        cells[1].operator(download_operators.ADDONRING_OT_download_files.bl_idname, text=button,
                          icon='IMPORT').slug = head.slug
    else:
        for cell in filter(None, cells[:2]):
            cell.label(text="")
    cells[2].operator(row_operators.ADDONRING_OT_toggle_ignored.bl_idname, text=ignore,
                      icon='HIDE_OFF' if head.ignored else 'HIDE_ON').key = head.key


def _draw_trial(layout, item):
    """Only for a plugin stopped by its author's maximum Blender version."""
    if item.on_trial:
        row = layout.row()
        row.label(text="On trial past the author's limit", icon='EXPERIMENTAL')
        row.operator(trial_operators.ADDONRING_OT_restore_trial.bl_idname,
                     icon='LOOP_BACK').key = item.key
    elif item.can_try:
        layout.operator(trial_operators.ADDONRING_OT_try_anyway.bl_idname,
                        icon='EXPERIMENTAL').key = item.key


CLASSES = (ADDONRING_UL_content, ADDONRING_PT_main)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
