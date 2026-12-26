# Downloads from Superhive, only after a click:
# - "Download" on a plugin version: saved in hub/<product>/, nothing installed;
# - "Download files...": any file of a product, into its folder in the hub, or
#   in the courses folder for courses and videos.
from pathlib import Path

import bpy
from bpy.props import IntProperty, StringProperty

from . import (hub_catalog, hub_index, hub_list, report, superhive_api, superhive_files,
               sync_download, sync_plan, versions, worker)
from .catalog_operators import write_catalog
from .operators import hub_directory, run_check
from .preferences import get_preferences
from .properties import get_state
from .version_compare import compare_versions

# Lines of the "Download files" window: it must fit on a laptop screen.
MAX_LINES = 16


def _courses_directory(context) -> Path:
    return Path(bpy.path.abspath(get_preferences(context).courses_directory))


def _is_course(context, slug: str) -> bool:
    """As the list shows it: a type chosen by the user, or guessed."""
    return any(row.slug == slug and row.item_type in ("course", "video")
               for row in get_state(context).rows if not row.child)


def _destination(context, slug: str, filename: str, course: bool) -> Path:
    root = (_courses_directory(context) if sync_plan.is_for_courses(filename, course)
            else hub_directory(context))
    return sync_plan.destination_folder(slug, root)


def plugin_job(context, row, head) -> dict:
    """The Superhive file of a line, to save in the folder of its product."""
    return {"order_item_id": row.order_item_id, "file_id": row.file_id,
            "filename": row.filename, "size": superhive_api.parse_size(row.size_text),
            "size_text": row.size_text, "product_slug": head.slug, "name": head.title,
            "folder": sync_plan.destination_folder(head.slug, hub_directory(context)),
            "kind": sync_plan.KIND_PLUGIN, "version_title": row.version_title,
            "blender_min": row.blender_min}


def start_downloads(operator, context, jobs: list[dict]) -> set[str]:
    state = get_state(context)
    client = worker.client(context)
    total = len(jobs)
    expected = sum(job.get("size") or 0 for job in jobs)
    received = [0]
    state.sync_progress = "Downloading..."

    def work(post, cancelled):
        finished = []

        def on_result(result):
            finished.append(result)
            show()

        def on_bytes(count):
            received[0] += count
            show()

        def show():
            done_mb = received[0] / (1024 * 1024)
            text = f"Downloading... {done_mb:.1f} MB"
            if total > 1:
                text += f", {len(finished)} / {total} files"
            post("progress", (text, received[0], max(expected, received[0], 1)))
        return sync_download.run_downloads(client, jobs, cancelled, on_result=on_result,
                                           on_bytes=on_bytes)
    return operator.start(context, work)


def finish_downloads(operator, context, results: list[dict]) -> None:
    """hub.json, journal, new list, then one line: what was downloaded."""
    state = get_state(context)
    hub = hub_directory(context)
    timestamp = worker.timestamp()
    problems = []
    try:
        sync_download.update_hub_json(hub, results, timestamp)
    except OSError as error:
        problems.append(f"hub.json not updated: {error}")
    try:
        journal = sync_download.write_journal(hub, results, timestamp)
    except OSError as error:
        journal = None
        problems.append(f"journal not written: {error}")
    outside = {}
    for result in results:
        if result["status"] in (sync_download.STATUS_DONE, sync_download.STATUS_SAME):
            try:
                Path(result["path"]).relative_to(hub)
            except ValueError:
                outside[result["product_slug"]] = str(Path(result["path"]).parent)
    if outside:
        # Where annex files went, kept with the product (mirror of the shop).
        error = write_catalog(context, lambda catalog: [
            catalog["products"].setdefault(slug, {}).update(downloaded_to=folder)
            for slug, folder in outside.items() if slug])
        if error:
            problems.append(error)
    run_check(context)
    done = [result for result in results if result["status"] == sync_download.STATUS_DONE]
    same = sum(1 for result in results if result["status"] == sync_download.STATUS_SAME)
    failed = sum(1 for result in results if result["status"] == sync_download.STATUS_FAILED)
    cancelled = sum(1 for result in results if result["status"] == sync_download.STATUS_CANCELLED)
    size_mb = sum(result["bytes"] for result in done) / (1024 * 1024)
    parts = [f"{len(done)} file(s) downloaded ({size_mb:.1f} MB)", f"{failed} failed"]
    if same:
        parts.append(f"{same} already there")
    if cancelled:
        parts.append(f"{cancelled} cancelled")
    message = ("Download cancelled" if cancelled and not (done or same or failed or problems)
               else ", ".join(parts + problems))
    if (failed or problems) and journal:
        message += f" (details in {journal.name})"
    worker.set_message(state, message, bool(failed or problems))
    operator.report({'WARNING'} if failed or problems else {'INFO'}, message)


class ADDONRING_OT_download_to_hub(worker.WorkerOperator, bpy.types.Operator):
    """Save it in your hub. Nothing is installed yet: the button then becomes Install or Update"""

    # Two clicks, two steps: first the hub, then Blender.
    bl_idname = "addonring.download_to_hub"
    bl_label = "Download"
    bl_options = {'INTERNAL'}

    # Line of the list, and the Superhive file.
    key: StringProperty()
    file_id: IntProperty()

    def execute(self, context):
        state = get_state(context)
        row = next((row for row in state.rows
                    if row.key == self.key and row.file_id == self.file_id), None)
        problem = worker.start_problem(context)
        if problem or row is None:
            self.report({'ERROR'}, problem or "Entry not found: press Refresh")
            return {'CANCELLED'}
        head = state.head_of(row)
        self._name = head.name
        # Only the button of the line itself promises something newer.
        self._installed = head.installed_version if row == head and head.install_kind else ""
        return start_downloads(self, context, [plugin_job(context, row, head)])

    def finish(self, context, results):
        finish_downloads(self, context, results)
        state, path = get_state(context), results[0]["path"]
        if not path:
            return
        hub_file = Path(path).relative_to(hub_directory(context)).as_posix()
        version = next((entry for entry in state.versions if entry.hub_file == hub_file), None)
        if version is None:
            problem = "no plugin found inside"
        elif self._installed and compare_versions(self._installed, version.version) in (0, 1):
            # The name promised a newer version, the archive says otherwise.
            problem = f"it holds version {version.version}, not a newer one"
        else:
            problem = version.issue or version.problem
        if version and version.problem == versions.PROBLEM_PLATFORM:
            # Asked for on purpose: kept for another computer.
            worker.set_message(state, f"{self._name} {version.version} is in the hub, for "
                               f"{hub_list.platform_text(version.platforms.split(', '))}", False)
            return
        if problem:
            message = f"{self._name}: saved in the hub, but {problem[0].lower()}{problem[1:]}"
            self.report({'WARNING'}, message)
        else:
            message = f"{self._name} {version.version} is in the hub, ready to install"
        worker.set_message(state, message, bool(problem))


def _fill_manual_files(state, catalog: dict, slug: str, known_ids: set, course: bool) -> None:
    state.manual_files.clear()
    state.manual_active = 0
    for file in superhive_files.for_choosing(hub_catalog.product_files(catalog, slug), slug,
                                             course):
        line = state.manual_files.add()
        line.filename = str(file.get("filename", ""))
        line.size_text = str(file.get("size_text", ""))
        line.size = float(superhive_api.parse_size(file.get("size_text")) or 0)
        line.file_id = int(file.get("file_id") or 0)
        line.order_item_id = int(file.get("order_item_id") or 0)
        line.kind = "downloaded" if line.file_id in known_ids else ""
        line.selected = False
    # A single file: nothing to choose.
    if len(state.manual_files) == 1:
        state.manual_files[0].selected = True


class ADDONRING_UL_files(bpy.types.UIList):
    """Files of a product, with a box to tick."""

    def draw_item(self, context, layout, data, item, icon, active_data,
                  active_property, index=0, flt_flag=0):
        row = layout.row()
        row.prop(item, "selected", text="")
        row.label(text=item.filename)
        right = row.row()
        right.alignment = 'RIGHT'
        right.label(text=("Downloaded, " if item.kind else "") + item.size_text)

    def filter_items(self, context, data, propname):
        files = getattr(data, propname)
        words = self.filter_name.lower().split()
        return [self.bitflag_filter_item if all(word in file.filename.lower() for word in words)
                else 0 for file in files], []


class ADDONRING_OT_download_files(bpy.types.Operator):
    """Files of a Superhive product, chosen by hand."""

    bl_idname = "addonring.download_files"
    bl_label = "Download files..."
    bl_description = (
        "Get any file of this product by hand: assets, documentation, videos, older "
        "versions. The list installs the plugins, this button is for the rest.\n"
        "A click opens the list of files with their sizes: tick the ones you want, then "
        "click Download. Nothing is downloaded before, and nothing is installed.\n"
        "The number counts the files of this product that are not on your disk, often older "
        "versions: you do not have to get them")
    bl_options = {'INTERNAL'}

    slug: StringProperty()

    def invoke(self, context, event):
        hub = hub_directory(context)
        catalog = hub_catalog.load_catalog(hub)
        # Files deleted by hand since count as not downloaded.
        # A zip copied into the hub by hand counts too, by its name.
        known_ids = hub_index.present_file_ids(hub, hub_index.load_hub_metadata(hub))
        known_ids |= {file.get("file_id") for file in hub_catalog.product_files(
            catalog, self.slug) if (hub / self.slug / str(file.get("filename"))).is_file()}
        _fill_manual_files(get_state(context), catalog, self.slug, known_ids,
                           _is_course(context, self.slug))
        if not len(get_state(context).manual_files):
            self.report({'WARNING'}, "No file known for this product: press Refresh first")
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(
            self, width=520, title=hub_catalog.product_name(catalog, self.slug) or self.slug,
            confirm_text="Download")

    def check(self, context):
        # A box was ticked: draw the total again.
        return True

    def draw(self, context):
        state = get_state(context)
        # A list that scrolls: a product may have 90 files, more than a screen.
        rows = min(max(len(state.manual_files), 3), MAX_LINES)
        self.layout.template_list("ADDONRING_UL_files", "", state, "manual_files",
                                  state, "manual_active", rows=rows, maxrows=rows)
        ticked = [file for file in state.manual_files if file.selected]
        size = report.format_size(sum(file.size for file in ticked) / 1024 ** 2)
        self.layout.label(text=f"{len(ticked)} file(s) ticked, {size}" if ticked
                          else "Tick the files you want", icon='CHECKBOX_HLT')
        course = _is_course(context, self.slug)
        for folder in sorted({_destination(context, self.slug, file.filename, course)
                              for file in ticked or state.manual_files}):
            self.layout.label(text=f"To {folder}", icon='FILE_FOLDER')

    def execute(self, context):
        if not any(file.selected for file in get_state(context).manual_files):
            self.report({'WARNING'}, "No file ticked")
            return {'CANCELLED'}
        problem = worker.start_problem(context)
        courses = _courses_directory(context)
        if not problem and not (courses.is_dir() or courses.parent.is_dir()) and any(
                sync_plan.is_for_courses(file.filename, _is_course(context, self.slug))
                for file in get_state(context).manual_files if file.selected):
            # An unplugged drive: do not create the folder somewhere else.
            problem = f"Courses folder not found, see the preferences: {courses}"
        if problem:
            self.report({'ERROR'}, problem)
            return {'CANCELLED'}
        # Another operator: this one ends with its window.
        bpy.ops.addonring.download_ticked(slug=self.slug)
        return {'FINISHED'}


class ADDONRING_OT_download_ticked(worker.WorkerOperator, bpy.types.Operator):
    """Download the ticked files, each into the folder of its product"""

    bl_idname = "addonring.download_ticked"
    bl_label = "Download"
    bl_options = {'INTERNAL'}

    slug: StringProperty()

    def execute(self, context):
        problem = worker.start_problem(context)
        if problem:
            self.report({'ERROR'}, problem)
            return {'CANCELLED'}
        course = _is_course(context, self.slug)
        name = hub_catalog.product_name(hub_catalog.load_catalog(hub_directory(context)),
                                        self.slug)
        jobs = [{"order_item_id": file.order_item_id, "file_id": file.file_id,
                 "filename": file.filename, "size": int(file.size) or None,
                 "size_text": file.size_text,
                 "folder": _destination(context, self.slug, file.filename, course),
                 "product_slug": self.slug, "name": name, "kind": "manual"}
                for file in get_state(context).manual_files if file.selected]
        return start_downloads(self, context, jobs)

    def finish(self, context, results):
        get_state(context).manual_files.clear()
        finish_downloads(self, context, results)


CLASSES = (ADDONRING_UL_files, ADDONRING_OT_download_to_hub, ADDONRING_OT_download_files,
           ADDONRING_OT_download_ticked)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
