"""An installed plugin against the hub, and the figures shown for a product.
hub_list joins these rows with the rest of the list.

Pure Python (no bpy): the operators only copy these rows into Blender
properties, so the whole comparison is unit-tested outside Blender.
"""
import os
import sys
from pathlib import Path

from . import hub_catalog, hub_index, matching, repositories, trial, versions
from .hub_index import TYPE_PLUGIN
from .version_compare import (
    STATE_BLENDER_EXTENSIONS,
    STATE_IGNORED,
    STATE_ON_TRIAL,
    compute_state,
    format_blender_range,
    format_version,
    pick_best_hub_entry,
)

# "All" value of the category and type filters.
FILTER_ALL = "ALL"
# States of hub files that are not installed plugins.
STATE_BACKUP = "Backup"
STATE_NOT_INSTALLED = "Not installed"
# States of Superhive products with no file in the hub.
STATE_NOT_DOWNLOADED = "Not downloaded"

# sys.platform values -> platform families used in hub entries.
_PLATFORM_FAMILIES = {"linux": "linux", "darwin": "macos", "win32": "windows"}
# Placeholder Blender version newer than any real one: used to show the
# newest archive when none is compatible with the running Blender.
ANY_BLENDER = (999, 0, 0)


def current_platform() -> str | None:
    return _PLATFORM_FAMILIES.get(sys.platform)


def _platform_unsure(matches: list[dict], shown: dict | None) -> bool:
    """True when the plugin has per-platform builds but the shown archive names none.

    Most add-ons are pure Python and name no platform, which is fine; the
    doubt only exists when other archives of the same plugin do.
    """
    return bool(shown and not shown.get("platforms")
                and any(entry.get("platforms") for entry in matches))


def _path_of(entry: dict) -> str:
    """Catalog key of a hub entry: its path in the hub (file name if flat)."""
    return entry.get("relative_path") or entry["filename"]


def _file_fields(entry: dict | None) -> dict:
    """Fields of the detail box that come from a hub file."""
    if not entry:
        return {"hub_file": "", "filename": "", "title": "", "size": 0, "large": False}
    return {"hub_file": _path_of(entry), "filename": entry["filename"],
            "title": entry.get("title", ""), "size": entry.get("size", 0),
            "large": entry.get("large", False)}


OFFICIAL_HOST = "extensions.blender.org"


def is_official_repository(remote_url: str) -> bool:
    """A repository synced with the Blender Extensions platform."""
    return OFFICIAL_HOST in (remote_url or "").lower()


def build_row(installed: dict, hub_entries: list[dict], mapping: dict[str, str],
              blender_version, catalog: dict, platform: str | None = None,
              official_repos=frozenset()) -> dict:
    """One list row for one installed plugin.

    official_repos: folder names of the repositories synced with
    extensions.blender.org; their plugins are updated by Blender, so the hub
    offers no version for them (found by repository, never by name).
    """
    plugin_id = installed.get("id", "")
    official = repositories.repository_name(installed.get("kind", "")) in official_repos
    ignored = hub_catalog.is_ignored(catalog, plugin_id)
    matches = matching.find_hub_entries(installed, hub_entries, mapping)
    best = pick_best_hub_entry(matches, blender_version, platform)
    # With no usable archive we still show the newest one for this
    # platform, so the user sees that the hub has something.
    shown = best or pick_best_hub_entry(matches, ANY_BLENDER, platform)
    # Ignored plugins are not compared: no state, hence no alert.
    if ignored:
        state = STATE_IGNORED
    elif installed.get("on_trial"):
        state = STATE_ON_TRIAL
    elif official:
        state = STATE_BLENDER_EXTENSIONS
    else:
        state = compute_state(installed, matches, blender_version, best)
    row = {
        "key": plugin_id,
        "item_type": TYPE_PLUGIN,
        "name": installed.get("name", ""),
        "kind": installed.get("kind", ""),
        "installed_version": format_version(installed.get("version")),
        "hub_version": format_version(shown.get("version")) if shown else "-",
        "hub_count": len(matches),
        "platform_unsure": _platform_unsure(matches, shown),
        "blender_range": format_blender_range(installed.get("blender_min"),
                                              installed.get("blender_max")),
        "state": state,
        "ignored": ignored,
        "categories": hub_catalog.plugin_categories(catalog, plugin_id),
        # Used only to know which hub files belong to installed plugins.
        "matched_files": [_path_of(entry) for entry in matches],
        # Where and how it is installed, for Install / Uninstall.
        "install_kind": (hub_index.PACKAGE_EXTENSION
                         if installed.get("kind", "").startswith("extension")
                         else hub_index.PACKAGE_LEGACY),
        "install_dir": installed.get("path", ""),
        "versions": [] if official else versions.build_version_rows(
            matches, installed.get("version"), blender_version, platform),
        "official": official,
        "on_trial": bool(installed.get("on_trial")),
        "can_try": trial.can_try(
            {**installed, "platforms": hub_index.platform_families(
                installed.get("platforms") or [])}, blender_version, platform),
    }
    row.update(_file_fields(shown))
    return row


def format_size(size_mb: float) -> str:
    # Small docs would all read "0.0 MB"; kilobytes keep them telling apart.
    if size_mb < 0.1:
        return f"{size_mb * 1024:.0f} KB"
    # Product folders can weigh gigabytes.
    return f"{size_mb / 1024:.2f} GB" if size_mb >= 1024 else f"{size_mb:.1f} MB"


def folder_sizes(hub_dir: Path) -> dict[str, tuple[int, int]]:
    """{product folder: (bytes, files)} for every file under it (archives,
    asset packs, videos...), plus "" for the whole hub."""
    sizes: dict[str, list[int]] = {"": [0, 0]}
    if not hub_dir.is_dir():
        return {"": (0, 0)}
    for root, _dirs, files in os.walk(hub_dir):
        relative = Path(root).relative_to(hub_dir)
        product = relative.parts[0] if relative.parts else ""
        for name in files:
            try:
                size = os.path.getsize(os.path.join(root, name))
            except OSError:
                continue
            for key in {product, ""}:
                entry = sizes.setdefault(key, [0, 0])
                entry[0] += size
                entry[1] += 1
    return {key: (value[0], value[1]) for key, value in sizes.items()}


def product_folder(row: dict, sizes: dict) -> str:
    """Folder of a line inside the hub, for its folder button: "." for a zip
    left at the top of the hub, "" when the hub holds nothing of it."""
    files = [row.get("hub_file", ""), *row.get("paths", ()),
             *(version["hub_file"] for version in row.get("versions", ()))]
    path = next((path for path in files if path), "")
    if path:
        return path.split("/", 1)[0] if "/" in path else "."
    slug = row.get("slug", "")
    return slug if slug and slug in sizes else ""


def add_details(rows: list[dict], hub_dir: Path, sizes: dict, catalog: dict,
                present_ids: set) -> None:
    """Size of the product folder and Superhive figures of each line."""
    for row in rows:
        path, slug = row.get("hub_file", ""), row.get("slug", "")
        folder = path.split("/", 1)[0] if "/" in path else ""
        row["product_size"], row["product_files"] = sizes.get(folder, (0, 0)) if folder else (0, 0)
        row["hub_folder"] = "" if row.get("child") else product_folder(row, sizes)
        files = hub_catalog.product_files(catalog, slug)
        product = catalog["products"].get(slug, {}) if slug else {}
        # A course is not in the hub: its own folder instead.
        outside = str(product.get("downloaded_to") or "")
        if not row.get("child") and not row["hub_folder"] and outside and Path(outside).is_dir():
            row["hub_folder"] = outside
        row["last_update"] = str(product.get("last_update") or "")
        row["no_longer_sold"] = bool(product.get("no_longer_sold"))
        row["files_known"] = len(files)
        # A zip copied into the hub by hand is there too, though hub.json
        # does not know it.
        row["files_to_get"] = sum(
            1 for file in files if file.get("file_id") not in present_ids
            and not (hub_dir / slug / str(file.get("filename"))).is_file())
