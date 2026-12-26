# "Refresh", one button instead of Check and Sync hub: reads the
# hub folder, then the Superhive purchases when there is a key. It downloads
# nothing. Superhive is only read on a click, never by itself.
import time

import bpy
from bpy.props import StringProperty

from . import hub_catalog, sync_plan, update_operators, worker
from .catalog_operators import write_catalog
from .operators import hub_directory, run_check
from .properties import get_state

# The list fills up during the reading, this often: each time it is rebuilt.
FILL_SECONDS = 2.0


def _duration(seconds: float) -> str:
    minutes, seconds = divmod(round(seconds), 60)
    return f"{minutes} min {seconds:02d} s" if minutes else f"{seconds} s"


class ADDONRING_OT_refresh(worker.WorkerOperator, bpy.types.Operator):
    """Read the hub folder again, then your Superhive purchases and the online
    repositories you ticked, to find new versions. Downloads nothing. Without a
    Superhive key, your purchases are not read"""

    bl_idname = "addonring.refresh"
    bl_label = "Refresh"

    def invoke(self, context, event):
        # First what is on this computer: shown at once, whatever comes next.
        self.execute(context)
        update_operators.ask_blender(context)
        state = get_state(context)
        problem = worker.start_problem(context)
        if problem:
            missing_key = problem == worker.NO_KEY_MESSAGE
            # The panel already asks for the key, with a button.
            worker.set_message(state, "Hub folder read, not Superhive" if missing_key
                               else "Hub folder read. " + problem, not missing_key)
            self.report({'INFO' if missing_key else 'WARNING'}, state.sync_message)
            return {'FINISHED'}
        client = worker.client(context)
        catalog = hub_catalog.load_catalog(hub_directory(context))
        state.sync_progress = "Reading Superhive..."
        self._received, self._filled = [], time.monotonic()
        self._started, self._count = time.monotonic(), 0
        # What is installed first: the updates show up at once.
        installed = {row.slug for row in state.rows if row.install_kind and row.slug}

        def skip(slug):
            # Ignored: never read. A course is read once, for its list of files.
            return hub_catalog.is_product_ignored(catalog, slug) or (
                hub_catalog.is_course(catalog, slug)
                and bool(hub_catalog.product_files(catalog, slug)))

        def work(post, cancelled):
            return client.purchases(
                on_progress=lambda done, total: post(
                    "progress", (f"Reading Superhive... {done} / {total}", done, total)),
                cancelled=cancelled, skip=skip, first=installed,
                on_item=lambda item: post("item", item))
        return self.start(context, work)

    def execute(self, context):
        """The hub folder only: all that a script or a test gets, no network."""
        level, message = run_check(context)
        self.report({level}, message)
        return {'FINISHED'}

    def receive(self, context, item):
        self._received.append(item)
        self._count += 1
        if time.monotonic() - self._filled >= FILL_SECONDS:
            self._fill(context)

    def _fill(self, context) -> str:
        """Remember what was read, downloaded or not (mirror of the shop), and
        show it. Returns an error message or ""."""
        received, self._received = self._received, []
        error = write_catalog(context, lambda catalog: sync_plan.record_purchases(
            catalog, received, worker.timestamp())) if received else ""
        self._filled = time.monotonic()
        return error

    def stopped(self, context):
        self._fill(context)

    def finish(self, context, result):
        count, failed = result
        state = get_state(context)
        error = self._fill(context)
        if error:
            worker.set_message(state, error, True)
            self.report({'ERROR'}, error)
            return
        updates = len(state.updates())
        message = (f"{count} purchases read in {_duration(time.monotonic() - self._started)}, "
                   f"{updates} update(s) available")
        if failed:
            message += f". Not read, try again later: {', '.join(failed[:3])}"
            message += "..." if len(failed) > 3 else ""
        worker.set_message(state, message, bool(failed))
        self.report({'WARNING'} if failed else {'INFO'}, message)


class ADDONRING_OT_refresh_product(worker.WorkerOperator, bpy.types.Operator):
    """Read this product only on Superhive: new versions and date of its last update"""

    bl_idname = "addonring.refresh_product"
    bl_label = "Refresh this product"
    bl_options = {'INTERNAL'}

    slug: StringProperty()

    def invoke(self, context, event):
        problem = worker.start_problem(context)
        if problem:
            self.report({'ERROR'}, problem)
            return {'CANCELLED'}
        product = hub_catalog.load_catalog(hub_directory(context))["products"].get(self.slug, {})
        items = product.get("order_item_ids") or []
        if not items:
            self.report({'WARNING'}, "Product not known yet: press Refresh first")
            return {'CANCELLED'}
        client = worker.client(context)
        get_state(context).sync_progress = "Reading Superhive..."
        return self.start(context, lambda post, cancelled: client.one_product(self.slug, items))

    def finish(self, context, purchases):
        state = get_state(context)
        error = write_catalog(context, lambda catalog: sync_plan.record_purchases(
            catalog, purchases, worker.timestamp()))
        worker.set_message(state, error or "Product read on Superhive", bool(error))


CLASSES = (ADDONRING_OT_refresh, ADDONRING_OT_refresh_product)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
