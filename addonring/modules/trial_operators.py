# "Try anyway" and "Restore": run a plugin past the maximum Blender version
# set by its author, and go back. The file work is in trial.py; this file
# asks first, then enables or unloads the plugin.
from pathlib import Path

import addon_utils
import bpy
from bpy.props import StringProperty

from . import trial
from .install_operators import find_row, finish, installed_module, snapshot
from .operators import run_check
from .properties import get_state
from .restart import purge_modules


def _enable(module: str) -> str:
    """Load the plugin; returns the error text, "" when it worked."""
    errors: list[str] = []
    # A refused plugin usually is still listed as enabled, with its own
    # preferences. Blender removes a listed add-on that fails to load when
    # default_set is on, and its preferences with it: only use it when the
    # plugin was not listed.
    listed = module in bpy.context.preferences.addons
    loaded = addon_utils.enable(module, default_set=not listed,
                                handle_error=lambda error: errors.append(str(error)))
    if loaded is not None:
        return ""
    return errors[0] if errors else "the plugin did not load"


def _unload(module: str) -> None:
    # Kept in Blender's add-on list (no default_set) so its preferences
    # survive; Blender refuses it again by itself at the next start.
    addon_utils.disable(module)
    purge_modules(module)


class _TrialOperator:
    """Shared by both buttons: the row they act on, and the question."""

    bl_options = {'REGISTER', 'INTERNAL'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(
            self, width=460, title=self.question, confirm_text=self.bl_label)

    def target(self, context):
        """(row, python module), or None after reporting why."""
        row = find_row(get_state(context), self.key)
        module = installed_module(row) if row is not None else ""
        if not module:
            self.report({'ERROR'}, "Plugin not found: press Refresh")
            return None
        return row, module


class ADDONRING_OT_try_anyway(_TrialOperator, bpy.types.Operator):
    bl_idname = "addonring.try_anyway"
    bl_label = "Try anyway"
    # Says plainly that a file is edited. Blender
    # adds the final period of a tooltip.
    bl_description = (
        "Removes the version limit from this add-on's own file (blender_manifest.toml) "
        "so you can try it. Blender itself is not modified. The add-on may not work "
        "correctly. The original file is kept, and you can restore it anytime")
    question = "Try anyway?"

    key: StringProperty()

    def draw(self, context):
        layout = self.layout
        row = find_row(get_state(context), self.key)
        if row is None:
            layout.label(text="Press Refresh first", icon='ERROR')
            return
        layout.label(text=f"{row.name} {row.installed_version}: made for Blender "
                          f"{row.blender_range}")
        layout.label(text="The version limit is removed from this add-on's own file:",
                     icon='INFO')
        layout.label(text=str(Path(row.install_dir) / trial.MANIFEST))
        layout.label(text="Blender itself is not modified. The original file is kept.")
        box = layout.box()
        box.alert = True
        box.label(text="It may not work correctly: test it on a copy of your scene",
                  icon='ERROR')

    def execute(self, context):
        target = self.target(context)
        if target is None:
            return {'CANCELLED'}
        row, module = target
        if not row.can_try:
            self.report({'ERROR'}, "This plugin is not blocked by a maximum Blender version")
            return {'CANCELLED'}
        name, folder = row.name, Path(row.install_dir)
        try:
            trial.start_trial(folder)
            error = _enable(module)
            if error:
                purge_modules(module)
                trial.restore(folder)
        except trial.TrialError as problem:
            run_check(context)
            self.report({'ERROR'}, str(problem))
            return {'CANCELLED'}
        run_check(context)
        if error:
            self.report({'ERROR'}, f"{name} does not load, original file restored: {error}")
            return {'CANCELLED'}
        self.report({'INFO'}, f"{name} is on trial. Use Restore to go back.")
        return {'FINISHED'}


class ADDONRING_OT_restore_trial(_TrialOperator, bpy.types.Operator):
    bl_idname = "addonring.restore_trial"
    bl_label = "Restore"
    bl_description = (
        "Ends the trial: unloads this add-on and puts back its original file, with the "
        "author's version limit. Blender itself is not modified. The add-on stays "
        "installed and keeps its preferences")
    question = "End the trial?"

    key: StringProperty()

    def draw(self, context):
        layout = self.layout
        row = find_row(get_state(context), self.key)
        if row is None:
            layout.label(text="Press Refresh first", icon='ERROR')
            return
        layout.label(text=f"{row.name} {row.installed_version}: put the original file back?")
        layout.label(text="Blender will refuse this add-on again.", icon='INFO')

    def execute(self, context):
        target = self.target(context)
        if target is None:
            return {'CANCELLED'}
        row, module = target
        name, folder = row.name, Path(row.install_dir)
        before = snapshot(row, False)
        try:
            # File first: if it cannot be restored, the plugin keeps running
            # and the list keeps saying so.
            trial.restore(folder)
        except trial.TrialError as problem:
            run_check(context)
            self.report({'ERROR'}, str(problem))
            return {'CANCELLED'}
        _unload(module)
        return finish(self, context, before, "", False, False,
                      f"{name}: original file restored.", [], name, "restored")


CLASSES = (ADDONRING_OT_try_anyway, ADDONRING_OT_restore_trial)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
