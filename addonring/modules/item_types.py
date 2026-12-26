"""Types of the hub list: Plugin, Assets, Documentation, Course, Video, plus
the user's own labels (25/12: one Type menu per line). "Ignored" is apart:
it hides a line and keeps its type.

Only a Plugin can be installed; everything else is download only.
Stored in catalog.json: products[slug].type or items[path].type, the labels
in "labels". "Ignored" of a product is its status, as before.
Pure Python (no bpy).
"""
from . import hub_catalog

COURSE = "course"
BUILT_IN = (("plugin", "Plugin"), ("asset", "Assets"), ("doc", "Documentation"),
            ("course", "Course"), ("video", "Video"))
_NAMES = dict(BUILT_IN)
# A label is stored as "label:<name>", so it never clashes with a built-in type.
LABEL_PREFIX = hub_catalog.LABEL_PREFIX


def type_name(item_type: str) -> str:
    return _NAMES.get(item_type) or item_type.removeprefix(LABEL_PREFIX)


def all_types(labels) -> list[tuple[str, str]]:
    return list(BUILT_IN) + [(LABEL_PREFIX + name, name) for name in labels]


def add_label(catalog: dict, name: str) -> str:
    """Type of a new label; an existing name (any case) is used again."""
    name = " ".join(name.split())
    if not name:
        return ""
    for value, known in all_types(catalog["labels"]):
        if known.lower() == name.lower():
            return value
    catalog["labels"].append(name)
    return LABEL_PREFIX + name


def set_type(catalog: dict, new_type: str, key: str, slug: str, paths, whole_product: bool) -> None:
    """Apply a choice of the Type menu to one line. "Ignored" does not change.

    key: line key (plugin id when installed); slug: its Superhive product or
    ""; paths: its files in the hub; whole_product: the line is the only one
    of its product, so the choice also holds for files downloaded later.
    """
    if is_installed(key):
        return  # An installed plugin is a plugin.
    if slug and whole_product:
        if hub_catalog.is_course(catalog, slug):
            # Older way to mark a course: the type says it now.
            hub_catalog.set_product_status(catalog, slug, "")
        catalog["products"].setdefault(slug, {})["type"] = new_type
        for path in paths:
            catalog["items"].get(path, {}).pop("type", None)
    else:
        for path in paths:
            catalog["items"].setdefault(path, {})["type"] = new_type


def set_ignored(catalog: dict, ignored: bool, key: str, slug: str, paths,
                whole_product: bool) -> None:
    """Hide a line or show it again. Its type is kept."""
    if is_installed(key):
        hub_catalog.set_ignored(catalog, key, ignored)
        return
    product = slug if whole_product else ""
    if product:
        if ignored and hub_catalog.is_course(catalog, product):
            # One status per product: "course" would be lost under "ignored".
            catalog["products"][product].setdefault("type", COURSE)
        hub_catalog.set_product_ignored(catalog, product, ignored)
    for path in paths:
        # A file of an ignored product needs no mark of its own.
        if (ignored and not product) or catalog["items"].get(path, {}).get("ignored"):
            hub_catalog.set_ignored(catalog, hub_catalog.file_key(path), ignored and not product)


def is_installed(key: str) -> bool:
    return not key.startswith((hub_catalog.FILE_KEY_PREFIX, hub_catalog.PRODUCT_KEY_PREFIX))
