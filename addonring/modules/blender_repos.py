"""What the online repositories of Blender offer.

Blender keeps a list of every plugin of a repository in <repository>/.blender_ext/
index.json, and renews it at its start or when asked. It is only read here: Blender
itself downloads and installs. Anything unexpected in it means "nothing offered".
Pure Python (no bpy).
"""
import json
import sys
from pathlib import Path

from .hub_index import platform_families
from .version_compare import pick_best_hub_entry

LIST_PATH = Path(".blender_ext") / "index.json"
# {path of a list: (its date, {plugin id: [entries]})}: a list may hold 1600 plugins.
_known: dict[str, tuple] = {}


def _entries(directory: Path) -> dict[str, list[dict]]:
    path = directory / LIST_PATH
    try:
        date = path.stat().st_mtime_ns
        if _known.get(str(path), (None,))[0] == date:
            return _known[str(path)][1]
        data = json.loads(path.read_text(encoding="utf-8"))
        # Plugins that the repository asks not to install any more.
        blocked = {entry.get("id") for entry in data.get("blocklist") or []}
        found: dict[str, list[dict]] = {}
        for entry in data["data"]:
            if entry.get("type") == "add-on" and entry["id"] not in blocked:
                found.setdefault(entry["id"], []).append(entry)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}
    _known[str(path)] = (date, found)
    return found


def _fits_python(entry: dict) -> bool:
    """"3.13" or "3": an entry that names no version fits all of them."""
    running = [str(number) for number in sys.version_info[:3]]
    wanted = [str(version).split(".") for version in entry.get("python_versions") or []]
    return not wanted or any(running[:len(parts)] == parts for parts in wanted)


def offered(directory: str, plugin_id: str, blender_version, platform: str | None) -> dict | None:
    """{"version", "size"} of the newest version for this Blender and system."""
    if not directory:
        return None
    best = pick_best_hub_entry([
        {"version": entry.get("version"), "size": entry.get("archive_size") or 0,
         "blender_min": entry.get("blender_version_min"),
         "blender_max": entry.get("blender_version_max"),
         "platforms": platform_families(entry.get("platforms") or [])}
        for entry in _entries(Path(directory)).get(plugin_id, []) if _fits_python(entry)],
        blender_version, platform)
    return best and {"version": best["version"], "size": best["size"]}
