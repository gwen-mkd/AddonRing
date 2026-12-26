"""Link each installed plugin to its archives in the hub.

Taken from matcher_plugin() of the old update tool, with one change: the
id read inside the archive is tried first, since it is the same id
Blender uses for the installed plugin.
Pure Python (no bpy).
"""
import json
from pathlib import Path

# Below this length a name is too generic to tell a plugin ("tools", "menu"...).
MIN_NAME_LENGTH = 5


def normalize_id(value: str) -> str:
    """"Some-Tool", "some tool" and "some_tool" become the same key."""
    return str(value or "").strip().lower().replace("-", "_").replace(" ", "_")


def load_mapping(path: Path) -> dict[str, str]:
    """mapping.json: lower-case Superhive title -> installed plugin id."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(key).strip().lower(): normalize_id(value) for key, value in data.items()}


def _by_archive_id(installed_id: str, entries: list[dict]) -> list[dict]:
    return [entry for entry in entries if normalize_id(entry.get("id")) == installed_id]


def _by_mapping(installed_id: str, entries: list[dict], mapping: dict[str, str]) -> list[dict]:
    return [entry for entry in entries
            if mapping.get(entry.get("title", "").strip().lower()) == installed_id]


def _by_slug(installed_id: str, entries: list[dict]) -> list[dict]:
    return [entry for entry in entries
            if entry.get("product_slug")
            and normalize_id(entry["product_slug"].replace("--", "")) == installed_id]


def _plain(name) -> str:
    return "".join(letter for letter in str(name or "").lower() if letter.isalnum())


def _by_name(installed_name: str, entries: list[dict]) -> list[dict]:
    """The whole name, never a part of it: "Easy Bevel 2" is another plugin than
    "Easy Bevel", and would be installed as its update (audit 26/12)."""
    name = _plain(installed_name)
    if len(name) < MIN_NAME_LENGTH:
        return []
    return [entry for entry in entries if _plain(entry.get("name")) == name]


def find_hub_entries(installed: dict, entries: list[dict],
                     mapping: dict[str, str]) -> list[dict]:
    """Hub archives of one installed plugin, from the most to the least reliable rule.

    The first rule that finds something wins, so a match by name never
    adds archives to a plugin already found by its id.
    """
    plugin_entries = [entry for entry in entries if entry.get("is_plugin")]
    installed_id = normalize_id(installed.get("id"))
    for matches in (
        _by_archive_id(installed_id, plugin_entries),
        _by_mapping(installed_id, plugin_entries, mapping),
        _by_slug(installed_id, plugin_entries),
        _by_name(installed.get("name", ""), plugin_entries),
    ):
        if matches:
            return matches
    return []


def line_keys(installed: list[dict]) -> list[str]:
    """One key per installed plugin: its id, and more words for the other copies
    of the same id (audit 26/12), or their buttons would act on the first one.
    An extension comes first: it is what replaces a legacy add-on."""
    order = sorted(range(len(installed)), key=lambda number: not str(
        installed[number].get("kind", "")).startswith("extension"))
    keys, seen = [""] * len(installed), set()
    for number in order:
        plugin = installed[number]
        plugin_id = plugin.get("id", "")
        keys[number] = f"{plugin_id}@{plugin.get('kind', '')}" if plugin_id in seen else plugin_id
        seen.add(plugin_id)
    return keys


def is_old_copy(plugin: dict, matched: list[dict], installed: list[dict]) -> bool:
    """Its newer kind is installed too: the legacy add-on that became an
    extension, or the plugin whose author changed the id."""
    own = normalize_id(plugin.get("id"))
    offered = {normalize_id(entry.get("id")) for entry in matched} - {own}
    legacy = not str(plugin.get("kind", "")).startswith("extension")
    for other in installed:
        other_id = normalize_id(other.get("id"))
        if other is not plugin and (other_id in offered or (
                legacy and other_id == own
                and str(other.get("kind", "")).startswith("extension"))):
            return True
    return False
