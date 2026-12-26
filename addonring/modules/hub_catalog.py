"""The user's own choices about the hub, kept in <hub>/__CONFIG/catalog.json.

Separate from hub.json on purpose: hub.json is rebuilt by the sync, and a
rebuild must never wipe categories, types or ignored entries.
Refresh writes only this file (a download also writes hub.json). Pure Python (no bpy).
"""
import json
import os
import shutil
import tempfile
from pathlib import Path

CATALOG_NAME = "catalog.json"
# Same folder name as hub_index.CONFIG_DIR_NAME (kept here so this module
# stays importable on its own).
CONFIG_DIR_NAME = "__CONFIG"
# Format 2: "ignored" and products[slug].status replace the
# "archived", "course" and "dont_remind" flags of format 1. Format 1 files
# are still read (converted in memory) for one version.
CATALOG_FORMAT = 2
# Starting list; the user extends it from the panel.
DEFAULT_CATEGORIES = ("Modeling", "Shaders", "Effects", "Rigging", "Animation",
                      "Scatter", "Interface", "Utilities")
# Types the user can set by hand on an archive that holds no detectable plugin
# ("plugin" covers add-ons we cannot read, e.g. the DivineCut trial).
MANUAL_ITEM_TYPES = ("plugin", "asset", "doc", "course", "video")
# The user's own labels, listed in "labels": download only.
LABEL_PREFIX = "label:"
# Keys starting with this prefix name a hub file, not a plugin id: hub
# items that are not installed (old blacklist, plugins whose licence no
# longer gets updates) are ignored by their path relative to the hub
# ("slug/file.zip"; a bare file name in a flat hub).
FILE_KEY_PREFIX = "file:"
# Key of a Superhive product with no file in the hub (not downloaded,
# ignored or course): "product:<slug>".
PRODUCT_KEY_PREFIX = "product:"


def is_item_type(value) -> bool:
    return isinstance(value, str) and (value in MANUAL_ITEM_TYPES
                                       or value.startswith(LABEL_PREFIX))


class CatalogError(Exception):
    """Raised with a short, user-facing message when catalog.json cannot be written."""


def empty_catalog() -> dict:
    return {"format": CATALOG_FORMAT, "categories": list(DEFAULT_CATEGORIES),
            "category_icons": {}, "repositories": ["hub"], "labels": [], "plugins": {},
            "items": {}, "products": {}}


def _upgrade(catalog: dict, changes: list | None = None) -> None:
    """Turn format 1 flags into format 2, in place; each change is noted."""
    def note(section, key, old, new):
        if changes is not None:
            changes.append({"section": section, "key": key, "from": old, "to": new})

    for section in ("plugins", "items"):
        for key, entry in catalog[section].items():
            if "archived" in entry:
                archived = bool(entry.pop("archived"))
                if "ignored" not in entry:
                    entry["ignored"] = archived
                note(section, key, f"archived={archived}", f"ignored={entry['ignored']}")
    for slug, entry in catalog["products"].items():
        old = {flag: bool(entry.pop(flag)) for flag in ("course", "archived", "dont_remind")
               if flag in entry}
        if not old:
            continue
        if "status" not in entry:
            # A course stays a course: it was the strongest flag in format 1.
            if old.get("course"):
                entry["status"] = STATUS_COURSE
            elif old.get("archived") or old.get("dont_remind"):
                entry["status"] = STATUS_IGNORED
        note("products", slug, ", ".join(f"{flag}={value}" for flag, value in old.items()),
             f"status={entry.get('status', '')}")


def _clean(data, changes: list | None = None) -> dict:
    """Keep only well-formed parts, so a hand-edited file never breaks the panel."""
    catalog = empty_catalog()
    if not isinstance(data, dict):
        return catalog
    if isinstance(data.get("categories"), list):
        catalog["categories"] = [str(name) for name in data["categories"] if str(name).strip()]
    if isinstance(data.get("repositories"), list):
        catalog["repositories"] = [str(key) for key in data["repositories"]]
    if isinstance(data.get("category_icons"), dict):
        catalog["category_icons"] = {str(name): str(icon) for name, icon
                                     in data["category_icons"].items() if icon}
    if isinstance(data.get("labels"), list):
        catalog["labels"] = [str(name) for name in data["labels"] if str(name).strip()]
    for key in ("plugins", "items", "products"):
        if isinstance(data.get(key), dict):
            catalog[key] = {str(name): dict(value) for name, value in data[key].items()
                            if isinstance(value, dict)}
    _upgrade(catalog, changes)
    return catalog


def catalog_path(hub_dir: Path) -> Path:
    """__CONFIG/catalog.json, or the root one left by a flat hub."""
    inside = hub_dir / CONFIG_DIR_NAME / CATALOG_NAME
    root = hub_dir / CATALOG_NAME
    if inside.is_file() or not root.is_file():
        return inside
    return root


def load_catalog(hub_dir: Path) -> dict:
    """catalog.json of the hub, or an empty catalog when missing or broken."""
    path = catalog_path(hub_dir)
    try:
        return _clean(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return empty_catalog()


def catalog_problem(hub_dir: Path) -> str:
    """Short message when catalog.json exists but cannot be read, else "".

    Why (audit 24/12): load_catalog() then gives an empty catalog, and
    saving that would wipe every choice of the user (ignored, categories, types).
    """
    path = catalog_path(hub_dir)
    if not path.exists():
        return ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        return (f"{path.name} cannot be read ({type(error).__name__}): it is left untouched "
                f"and nothing is saved until it is fixed or restored from "
                f"{CONFIG_DIR_NAME}/backup-*")
    if not isinstance(data, dict):
        return (f"{path.name} is not a JSON object: it is left untouched and nothing "
                f"is saved until it is fixed or restored from {CONFIG_DIR_NAME}/backup-*")
    return ""


def save_catalog(hub_dir: Path, catalog: dict) -> None:
    """Write __CONFIG/catalog.json atomically: a crash mid-write never leaves
    half a file. Always written in __CONFIG/, created when missing.
    Refuses (CatalogError) when the current file exists but is unreadable."""
    problem = catalog_problem(hub_dir)
    if problem:
        raise CatalogError(problem)
    config_dir = hub_dir / CONFIG_DIR_NAME
    target = config_dir / CATALOG_NAME
    try:
        config_dir.mkdir(exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=config_dir, prefix=".catalog-", suffix=".json")
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(catalog, stream, indent=2, ensure_ascii=False, sort_keys=True)
        # mkstemp makes the file owner-only (0600); keep normal permissions.
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(temporary, 0o666 & ~umask)
        os.replace(temporary, target)
    except OSError as error:
        raise CatalogError(f"Cannot write {target}: {error}") from error


def status_counts(catalog: dict) -> dict:
    """How many entries are ignored / courses, for the migration journal."""
    return {
        "ignored_plugins": sum(1 for entry in catalog["plugins"].values() if entry.get("ignored")),
        "ignored_files": sum(1 for entry in catalog["items"].values() if entry.get("ignored")),
        "ignored_products": sum(1 for slug in catalog["products"]
                                if is_product_ignored(catalog, slug)),
        "courses": sum(1 for slug in catalog["products"] if is_course(catalog, slug)),
    }


def _old_counts(data: dict) -> dict:
    """Same counters, read from a format 1 file."""
    def flagged(section, flag):
        entries = data.get(section) if isinstance(data.get(section), dict) else {}
        return sum(1 for entry in entries.values() if isinstance(entry, dict) and entry.get(flag))
    return {"archived_plugins": flagged("plugins", "archived"),
            "archived_files": flagged("items", "archived"),
            "archived_products": flagged("products", "archived"),
            "dont_remind_products": flagged("products", "dont_remind"),
            "courses": flagged("products", "course")}


def migrate_file(hub_dir: Path, timestamp: str) -> dict | None:
    """Rewrite a format 1 catalog.json in format 2, once.

    Backs the old file up in __CONFIG/backup-<timestamp>/ first and writes
    __CONFIG/migration-status-<timestamp>.json (what changed, counts before
    and after). Returns that summary, or None when there is nothing to do.
    """
    path = catalog_path(hub_dir)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    version = data.get("format", 1) if isinstance(data, dict) else None
    if not isinstance(version, int) or version >= CATALOG_FORMAT:
        return None
    config_dir = hub_dir / CONFIG_DIR_NAME
    backup_dir = config_dir / f"backup-{timestamp}"
    try:
        backup_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup_dir / CATALOG_NAME)
    except OSError as error:
        raise CatalogError(f"Cannot back up {path}: {error}") from error
    changes: list = []
    catalog = _clean(data, changes)
    save_catalog(hub_dir, catalog)
    summary = {"timestamp": timestamp, "backup": str(backup_dir / CATALOG_NAME),
               "before": _old_counts(data), "after": status_counts(catalog),
               "changes": changes}
    _write_json(config_dir / f"migration-status-{timestamp}.json", summary)
    return summary


def backup_before_labels(hub_dir: Path, timestamp: str) -> Path | None:
    """Copy catalog.json once, before the first write that adds "labels":
    an older AddonRing would drop them, this keeps the way back open."""
    path = catalog_path(hub_dir)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict) or "labels" in data:
        return None
    target = hub_dir / CONFIG_DIR_NAME / f"backup-{timestamp}" / CATALOG_NAME
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(path, target)
    except OSError as error:
        raise CatalogError(f"Cannot back up {path}: {error}") from error
    return target


def _write_json(path: Path, data) -> None:
    try:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as error:
        raise CatalogError(f"Cannot write {path}: {error}") from error


def _plugin(catalog: dict, plugin_id: str) -> dict:
    return catalog["plugins"].setdefault(plugin_id, {})


def file_key(relative_path: str) -> str:
    return FILE_KEY_PREFIX + relative_path


def product_of(key: str) -> str:
    """Product folder of a file key ("" for a file at the hub root)."""
    path = key[len(FILE_KEY_PREFIX):] if key.startswith(FILE_KEY_PREFIX) else ""
    return path.split("/", 1)[0] if "/" in path else ""


# One status per Superhive product (17/12, "mirror of the shop"):
# catalog.json remembers every purchase, downloaded or not. Only the
# statuses the user sets are stored (products[slug].status); the rest is computed
# from the hub files.
# "Ignored" replaces Archived, the old blacklist and "Don't remind me":
# never read on Superhive again, hidden unless "Show ignored" is on.
STATUS_IGNORED = "ignored"
# Courses (formations) never go in the hub: their files go to the courses
# folder of the preferences.
STATUS_COURSE = "course"
STORED_STATUSES = (STATUS_IGNORED, STATUS_COURSE)


def stored_status(catalog: dict, slug: str) -> str:
    """"ignored", "course" or "" (nothing set by the user)."""
    status = catalog["products"].get(slug, {}).get("status", "") if slug else ""
    return status if status in STORED_STATUSES else ""


def set_product_status(catalog: dict, slug: str, status: str) -> None:
    """Set "ignored" / "course", or clear it with ""."""
    if status and status not in STORED_STATUSES:
        raise ValueError(f"Unknown product status: {status}")
    product = catalog["products"].setdefault(slug, {})
    if status:
        product["status"] = status
    else:
        product.pop("status", None)


def is_product_ignored(catalog: dict, slug: str) -> bool:
    return stored_status(catalog, slug) == STATUS_IGNORED


def set_product_ignored(catalog: dict, slug: str, ignored: bool) -> None:
    """Ignoring a course turns it into a plain ignored product; un-ignoring
    only clears "ignored" (a course stays a course)."""
    if ignored:
        set_product_status(catalog, slug, STATUS_IGNORED)
    elif is_product_ignored(catalog, slug):
        set_product_status(catalog, slug, "")


def is_course(catalog: dict, slug: str) -> bool:
    """True when this product is a course, kept out of the hub: by its type,
    or by its status (before 0.8.1)."""
    return stored_status(catalog, slug) == STATUS_COURSE or product_type(catalog, slug) == "course"


def product_name(catalog: dict, slug: str) -> str:
    """Superhive name of a product, stored so its rows have a title."""
    return str(catalog["products"].get(slug, {}).get("name") or "")


def record_purchase(catalog: dict, slug: str, name: str, order_item_id, files: list[dict],
                    creator_slug: str = "", seen_at: str = "") -> None:
    """Remember a purchased product and its files, downloaded or not."""
    if not slug:
        return
    product = catalog["products"].setdefault(slug, {})
    product.update(name=name or product.get("name", ""), last_seen=seen_at)
    items = product.setdefault("order_item_ids", [])
    if order_item_id not in items:
        items.append(order_item_id)
    if creator_slug:
        product["creator_slug"] = creator_slug
    known = {entry.get("file_id"): entry for entry in product.get("files", [])
             if isinstance(entry, dict)}
    for file in files:
        known[file["id"]] = {"file_id": file["id"], "filename": file["filename"],
                             "size_text": file.get("size_text", ""),
                             "order_item_id": order_item_id}
        # Tells which Blender a file is for.
        if file.get("version_title"):
            known[file["id"]]["version_title"] = file["version_title"]
    product["files"] = sorted(known.values(), key=lambda entry: str(entry["filename"]).lower())


def product_files(catalog: dict, slug: str) -> list[dict]:
    """Superhive files recorded for a product by the last Refresh."""
    files = catalog["products"].get(slug, {}).get("files", []) if slug else []
    return [file for file in files if isinstance(file, dict)] if isinstance(files, list) else []


def product_key(slug: str) -> str:
    return PRODUCT_KEY_PREFIX + slug


def is_ignored(catalog: dict, key: str) -> bool:
    """key is a plugin id, file_key(relative_path) for a hub file, or
    product_key(slug); a file is ignored on its own or through its product."""
    if key.startswith(FILE_KEY_PREFIX):
        own = catalog["items"].get(key[len(FILE_KEY_PREFIX):], {}).get("ignored")
        return bool(own) or is_product_ignored(catalog, product_of(key))
    if key.startswith(PRODUCT_KEY_PREFIX):
        return is_product_ignored(catalog, key[len(PRODUCT_KEY_PREFIX):])
    return bool(catalog["plugins"].get(key, {}).get("ignored"))


def set_ignored(catalog: dict, key: str, ignored: bool) -> None:
    """Ignored entries stay on disk; they are hidden, never checked nor synced."""
    if key.startswith(FILE_KEY_PREFIX):
        catalog["items"].setdefault(key[len(FILE_KEY_PREFIX):], {})["ignored"] = bool(ignored)
    elif key.startswith(PRODUCT_KEY_PREFIX):
        set_product_ignored(catalog, key[len(PRODUCT_KEY_PREFIX):], ignored)
    else:
        _plugin(catalog, key)["ignored"] = bool(ignored)


def plugin_categories(catalog: dict, plugin_id: str) -> list[str]:
    categories = catalog["plugins"].get(plugin_id, {}).get("categories", [])
    return [str(name) for name in categories] if isinstance(categories, list) else []


def toggle_category(catalog: dict, plugin_id: str, category: str) -> None:
    """Add the category to the plugin, or remove it if it is already there."""
    categories = plugin_categories(catalog, plugin_id)
    if category in categories:
        categories.remove(category)
    else:
        categories.append(category)
    _plugin(catalog, plugin_id)["categories"] = sorted(categories)


def add_category(catalog: dict, name: str) -> bool:
    """Add a category to the list; False when empty or already there."""
    name = name.strip()
    if not name or name.lower() in (known.lower() for known in catalog["categories"]):
        return False
    catalog["categories"].append(name)
    return True


def toggle_repository(catalog: dict, key: str) -> None:
    """Show or hide the plugins of a source (see repositories.py)."""
    shown = catalog["repositories"]
    catalog["repositories"] = [other for other in shown if other != key] + (
        [] if key in shown else [key])


def rename_category(catalog: dict, old: str, new: str) -> bool:
    """New name everywhere, same place in the list: nothing is sorted again.
    False when the name is empty or already used."""
    new = new.strip()
    others = [known.lower() for known in catalog["categories"] if known != old]
    if not new or old not in catalog["categories"] or new.lower() in others:
        return False
    entries = [entry for section in ("plugins", "products") for entry in catalog[section].values()
               if isinstance(entry.get("categories"), list)]
    for entry in [catalog, *entries]:
        entry["categories"] = [new if name == old else name for name in entry["categories"]]
    icon = catalog["category_icons"].pop(old, "")
    if icon:
        catalog["category_icons"][new] = icon
    return True


def category_use_count(catalog: dict, name: str) -> int:
    """How many plugins and products carry this category."""
    return sum(1 for section in ("plugins", "products")
               for entry in catalog[section].values()
               if isinstance(entry.get("categories"), list) and name in entry["categories"])


def remove_category(catalog: dict, name: str) -> int:
    """Delete a category from the list and from every plugin and product.

    Returns how many plugins and products lost it (0 when it was unused).
    """
    catalog["categories"] = [known for known in catalog["categories"] if known != name]
    catalog["category_icons"].pop(name, None)
    removed = 0
    for section in ("plugins", "products"):
        for entry in catalog[section].values():
            categories = entry.get("categories")
            if isinstance(categories, list) and name in categories:
                entry["categories"] = [known for known in categories if known != name]
                removed += 1
    return removed


def item_type(catalog: dict, relative_path: str, guessed_type: str) -> str:
    """Type chosen by the user for an archive, else for its product, else the guessed one."""
    chosen = catalog["items"].get(relative_path, {}).get("type")
    if is_item_type(chosen):
        return chosen
    product = relative_path.split("/", 1)[0] if "/" in relative_path else ""
    return product_type(catalog, product) or guessed_type


# Type of a whole product (17/12: a plugin may come with asset packs or
# lessons, and stays a plugin). Used for its files that have no type of their own.
def product_type(catalog: dict, slug: str) -> str:
    chosen = catalog["products"].get(slug, {}).get("type", "") if slug else ""
    return chosen if is_item_type(chosen) else ""
