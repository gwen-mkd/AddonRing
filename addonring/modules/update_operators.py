# Updates of installed plugins: "Update all", with one confirmation, and
# the plugins of the other repositories of Blender. Each plugin goes the way its own
# button would: Superhive file into the hub, hub archive into Blender, or Blender's
# own update for a plugin of an online repository. Never a plugin that is not
# installed, ignored, or without a version for this Blender: they have no "update".
from pathlib import Path

import bpy
from bpy.props import StringProperty

from . import download_operators, install_operators, report, repositories, worker
from .operators import declared_repositories, run_check
from .properties import get_state
from .version_compare import STATE_OLD_COPY

# Lines of the confirmation before it scrolls: it must fit on a laptop screen.
MAX_LINES = 16
SYNC, INSTALL = 'EXTENSIONS_OT_repo_sync', 'EXTENSIONS_OT_package_install'


def _blender_is_running(operator_type: str) -> bool:
    return any(operator.bl_idname == operator_type
               for window in bpy.context.window_manager.windows
               for operator in window.modal_operators)


def _needs_network(repository) -> bool:
    return not repository.remote_url.startswith("file://")


def ask_blender(context) -> None:
    """Renew the lists of the online repositories that are ticked in "Repositories".
    Blender does it in the background; the list is then drawn again."""
    shown = {item.key for item in get_state(context).repositories if item.shown}
    asked = False
    for repository in context.preferences.extensions.repos:
        if (repository.enabled and repository.use_remote_url
                and Path(repository.directory).name in shown
                and (bpy.app.online_access or not _needs_network(repository))):
            try:
                bpy.ops.extensions.repo_sync('INVOKE_DEFAULT',
                                             repo_directory=repository.directory)
                asked = True
            except RuntimeError as error:
                print(f"AddonRing: {repository.name} not read: {error}")
    if asked and not bpy.app.timers.is_registered(_after_sync):
        bpy.app.timers.register(_after_sync, first_interval=0.5)


def _after_sync():
    context = bpy.context
    if _blender_is_running(SYNC) or get_state(context).sync_running:
        return 0.5
    run_check(context)
    worker.redraw(context)
    return None


class _Reports:
    """Stands in for the operator, to keep its last message."""

    text = ""

    def report(self, _level, text):
        self.text = text


class ADDONRING_OT_run_updates(worker.WorkerOperator, bpy.types.Operator):
    """Update these plugins, one after the other"""

    bl_idname = "addonring.run_updates"
    bl_label = "Update"
    bl_options = {'INTERNAL'}

    # One key per line.
    keys: StringProperty()

    def execute(self, context):
        state = get_state(context)
        if worker.is_busy() or state.sync_running:
            self.report({'ERROR'}, worker.BUSY_MESSAGE)
            return {'CANCELLED'}
        keys = self.keys.split("\n")
        self._todo = [{"key": row.key, "name": row.name, "old": row.installed_version,
                       "new": row.available}
                      for row in state.updates() if row.key in keys]
        self._done, self._failed = [], []
        self._current, self._total = None, len(self._todo)
        self._installing = self._waiting = self._stopped = False
        if not self._todo:
            self.report({'WARNING'}, "No update to do: press Refresh")
            return {'CANCELLED'}
        rows = {row.key: row for row in state.updates()}
        far = [job for job in self._todo if rows[job["key"]].source == repositories.HUB
               and not rows[job["key"]].hub_file]
        problem = worker.start_problem(context) if far else ""
        if problem:
            for job in far:
                self._fail(job, problem)
            far = []
        if far:
            for job in far:
                job["file_id"] = rows[job["key"]].file_id
            return download_operators.start_downloads(self, context, [
                download_operators.plugin_job(context, rows[job["key"]], rows[job["key"]])
                for job in far])
        self._start_installs(context)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def _fail(self, job, reason):
        self._failed.append(f"{job['name']} ({reason.strip().rstrip('.')})")
        if job in self._todo:
            self._todo.remove(job)

    # --- first the files of Superhive, all together
    def finish(self, context, results):
        download_operators.finish_downloads(self, context, results)
        missing = {result["file_id"]: result for result in results if not result["path"]}
        self._stopped = worker.is_cancelled()
        for job in [job for job in self._todo if job.get("file_id") in missing]:
            if not self._stopped:
                self._fail(job, missing[job["file_id"]]["error"] or "not downloaded")
        self._start_installs(context)

    # --- then Blender, one plugin per step so that the progress is drawn
    def _start_installs(self, context):
        if not self._stopped:
            worker.set_installing(True)
        self._installing = True
        get_state(context).sync_running = True
        self._follow(context)

    def modal(self, context, event):
        if not self._installing:
            result = super().modal(context, event)
            return {'PASS_THROUGH'} if self._installing else result
        if event.type != 'TIMER':
            return {'PASS_THROUGH'}
        if self._waiting:
            if _blender_is_running(INSTALL):
                return {'PASS_THROUGH'}
            self._waiting = False
            self._conclude(context, "Blender could not install it, see its message")
        elif self._current:
            self._install(context)
        if not self._waiting:
            if not self._todo or self._stopped or worker.is_cancelled():
                self._end(context)
                return {'FINISHED'}
            self._current = self._todo.pop(0)
            number = self._total - len(self._todo)
            state = get_state(context)
            state.sync_progress = f"Updating {number} / {self._total}: {self._current['name']}"
            state.sync_factor = (number - 1) / self._total
        worker.redraw(context)
        return {'PASS_THROUGH'}

    def _install(self, context):
        row = install_operators.find_row(get_state(context), self._current["key"])
        reports, reason = _Reports(), ""
        try:
            if row is None or row.action != "update":
                reason = (row.issue if row else "") or "the file does not hold a newer version"
            elif row.source != repositories.HUB:
                self._install_by_blender(context, row)
                return
            else:
                area = next((area for area in context.window.screen.areas
                             if area.type == 'VIEW_3D'), None)
                # Blender redraws the area where its button was clicked.
                with context.temp_override(area=area):
                    install_operators.install_archive(reports, context, row.key, row.hub_file)
                reason = reports.text
        except Exception as error:  # noqa: BLE001 - one plugin must not stop the others
            reason = str(error)
        self._conclude(context, reason)

    def _install_by_blender(self, context, row):
        repository = declared_repositories().get(row.source, {})
        entry = next((entry for entry in context.preferences.extensions.repos
                      if entry.directory == repository.get("directory")), None)
        if entry is None:
            raise RuntimeError("its repository is turned off in Blender")
        if _needs_network(entry) and not bpy.app.online_access:
            raise RuntimeError(worker.OFFLINE_MESSAGE)
        self._before = install_operators.snapshot(row, False)
        # A plugin turned off on purpose stays off.
        self._waiting = 'RUNNING_MODAL' in bpy.ops.extensions.package_install(
            'INVOKE_DEFAULT', repo_directory=entry.directory, pkg_id=Path(row.install_dir).name,
            enable_on_install=self._before["enabled"])
        if not self._waiting:
            raise RuntimeError("Blender could not start")

    def _conclude(self, context, reason):
        """Judged by what is installed now, not by what was said."""
        job, self._current = self._current, None
        run_check(context)
        row = install_operators.find_row(get_state(context), job["key"])
        # The new kind of the plugin is there, beside the old one.
        replaced = row is not None and row.state == STATE_OLD_COPY
        if row is None or (row.installed_version == job["old"] and not replaced):
            self._fail(job, reason or "not installed")
            return
        if row.source != repositories.HUB:
            install_operators.finish(_Reports(), context, self._before, self._before["module"],
                                     self._before["enabled"], False, "", [], row.name,
                                     "updated")
        self._done.append(f"{job['name']} {job['new'] if replaced else row.installed_version}")

    def _end(self, context):
        worker.set_installing(False)
        self._stop(context)
        run_check(context)
        parts = [f"{len(self._done)} updated: {', '.join(self._done)}" if self._done
                 else "Nothing updated"]
        if self._failed:
            parts.append(f"{len(self._failed)} failed: {', '.join(self._failed)}")
        if self._todo:
            parts.append(f"Cancelled, not done: {', '.join(job['name'] for job in self._todo)}")
        message = ". ".join(parts)
        worker.set_message(get_state(context), message, bool(self._failed))
        self.report({'WARNING'} if self._failed else {'INFO'}, message)
        worker.redraw(context)

    def cancel(self, context):
        worker.set_installing(False)
        super().cancel(context)


class ADDONRING_UL_updates(bpy.types.UIList):
    """Every plugin that "Update All" is about to update."""

    keys: set[str] = set()

    def draw_item(self, context, layout, data, item, icon, active_data,
                  active_property, index=0, flt_flag=0):
        if item.source != repositories.HUB:
            source = next((entry.name for entry in data.repositories
                           if entry.key == item.source), item.source)
        else:
            source = "From the hub" if item.hub_file else "From Superhive"
        name = layout.split(factor=0.42)
        name.label(text=item.name)
        versions = name.split(factor=0.5)
        versions.label(text=f"{item.installed_version} -> {item.available}")
        versions.label(text=source)

    def filter_items(self, context, data, propname):
        return [self.bitflag_filter_item if not row.child and row.key in self.keys else 0
                for row in getattr(data, propname)], []


class ADDONRING_OT_update_all(bpy.types.Operator):
    """Update every installed plugin of the ticked repositories. You review them all
    before anything starts"""

    bl_idname = "addonring.update_all"
    bl_label = "Update All"
    bl_options = {'INTERNAL'}

    @staticmethod
    def _keys(context) -> list[str]:
        return [row.key for row in get_state(context).updates()]

    def invoke(self, context, event):
        self._reviewed = self._keys(context)
        if not self._reviewed:
            self.report({'INFO'}, "No update to do")
            return {'CANCELLED'}
        ADDONRING_UL_updates.keys = set(self._reviewed)
        count = len(self._reviewed)
        return context.window_manager.invoke_props_dialog(
            self, width=520, confirm_text="Update All",
            title="Update this plugin?" if count == 1 else f"Update these {count} plugins?")

    def draw(self, context):
        state, count = get_state(context), len(self._reviewed)
        # A list that scrolls: all of them can be reviewed, however many.
        rows = min(max(count, 3), MAX_LINES)
        self.layout.template_list("ADDONRING_UL_updates", "", state, "rows",
                                  state, "update_active", rows=rows, maxrows=rows)
        if count > MAX_LINES:
            self.layout.label(text=f"{count} plugins: scroll to see them all", icon='INFO')

    def execute(self, context):
        # Exactly what was reviewed. Another operator: this one ends with its window.
        keys = getattr(self, "_reviewed", None) or self._keys(context)
        bpy.ops.addonring.run_updates(keys="\n".join(keys))
        return {'FINISHED'}


class ADDONRING_OT_update_from_repository(bpy.types.Operator):
    """Blender downloads the new version from its repository and installs it: asks first"""

    bl_idname = "addonring.update_from_repository"
    bl_label = "Update"
    bl_options = {'INTERNAL'}

    key: StringProperty()

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=420, title="Update?",
                                                          confirm_text="Update")

    def draw(self, context):
        state = get_state(context)
        row = install_operators.find_row(state, self.key)
        if row is None:
            self.layout.label(text="Press Refresh first", icon='ERROR')
            return
        name = next((item.name for item in state.repositories if item.key == row.source), "")
        self.layout.label(text=f"{row.name}: {row.installed_version} -> {row.available}")
        self.layout.label(text=f"By Blender, from {name} ({report.format_size(row.size_mb)})",
                          icon='URL')

    def execute(self, context):
        bpy.ops.addonring.run_updates(keys=self.key)
        return {'FINISHED'}


CLASSES = (ADDONRING_UL_updates, ADDONRING_OT_run_updates, ADDONRING_OT_update_all,
           ADDONRING_OT_update_from_repository)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    if bpy.app.timers.is_registered(_after_sync):
        bpy.app.timers.unregister(_after_sync)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
