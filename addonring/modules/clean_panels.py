"""Optional: the same categories in AddonRing and in the Clean Panels add-on.

Clean Panels keeps its groups in <config>/CP-Config.json: a list of
{"name": group, "panels": "Plugin A,Plugin B"}, by displayed plugin name.
That file is its own business and may change: anything unexpected raises
CleanPanelsError. It is only read, never written: for the other way (the user
25/12) a new file is made from a copy, and the user imports it there.
Pure Python (no bpy).
"""
import copy
import json
from pathlib import Path

CONFIG_NAME = "CP-Config.json"
GROUPS_KEY = "workspace_categories"
# Names that change nothing else: used to find a plugin from its tab entry.
RENAMING_KEY = "addon_info_for_renaming"
# Same idea, other word: only a first proposal, the user chooses.
_SIMILAR = {"fx": "Effects", "vfx": "Effects", "rig": "Rigging", "edit": "Modeling",
            "model": "Modeling", "mesh": "Modeling", "shader": "Shaders",
            "material": "Shaders", "anim": "Animation", "ui": "Interface"}
NO_IMPORT = ""
# Limits and default of Clean Panels itself.
MAX_GROUPS = 50
DEFAULT_ICON = "COLLAPSEMENU"
# How the names of our own files end.
OUTPUT_END = "-addonring.json"


class CleanPanelsError(Exception):
    """Raised with a short, user-facing message; nothing was changed."""


def _names(text) -> list[str]:
    return [name.strip() for name in str(text or "").split(",") if name.strip()]


def _plugin_ids(data: dict) -> dict[str, str]:
    """{displayed name: plugin id}, for the names that are not the plugin's own."""
    return {str(entry["display_name"]): str(entry["identifier"]).rpartition(".")[2]
            for entry in data.get(RENAMING_KEY) or []
            if entry.get("display_name") and entry.get("identifier")}


def read_groups(config_dir: Path) -> tuple[list[tuple[str, list[str]]], dict, dict]:
    """([(group, [plugin names])], {displayed name: plugin id}, {group: icon})."""
    path = config_dir / CONFIG_NAME
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        groups = [(str(group["name"]).strip(), _names(group["panels"]))
                  for group in data[GROUPS_KEY]]
        ids = _plugin_ids(data)
        icons = {str(group["name"]).strip(): str(group.get("icon") or "")
                 for group in data[GROUPS_KEY]}
    except FileNotFoundError:
        raise CleanPanelsError("Clean Panels has no saved groups yet") from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise CleanPanelsError("The file of Clean Panels cannot be read: its format may have "
                               "changed. Nothing was imported") from None
    groups = [(name, plugins) for name, plugins in groups if name and plugins]
    if not groups:
        raise CleanPanelsError("Clean Panels has no group with plugins")
    return groups, ids, icons


def _meaning(name: str) -> str:
    """"Fx", "vfx" and "Effects" are one category."""
    name = name.strip().lower()
    return _SIMILAR.get(name, name).lower()


def similar_category(group: str, categories: list[str]) -> str:
    """Category proposed for a group: same name, or a well known synonym."""
    same = [name for name in categories if name.lower() == group.strip().lower()]
    return next(iter(same + [name for name in categories if _meaning(name) == _meaning(group)]),
                NO_IMPORT)


def match_plugins(groups, ids: dict[str, str], installed: list[dict]) -> list[dict]:
    """One entry per plugin of a group: group, name, id ("" when unknown here)
    and the categories it already has. installed: [{"id", "name", "categories",
    "hidden"}]; a plugin hidden in our list is hidden here too."""
    by_name = {plugin["name"].lower(): plugin for plugin in installed}
    by_id = {plugin["id"]: plugin for plugin in installed}
    found = []
    for group, names in groups:
        for name in names:
            plugin = by_name.get(name.lower()) or by_id.get(ids.get(name, ""))
            if plugin and plugin.get("hidden"):
                continue
            found.append({"group": group, "name": name, "id": plugin["id"] if plugin else "",
                          "categories": list(plugin["categories"]) if plugin else []})
    return found


def apply_import(catalog: dict, choices: list[tuple[str, str]],
                 icons: dict[str, str] | None = None) -> int:
    """choices: (plugin id, category). Categories are only added, never
    removed; a new category joins the list. icons: {category: icon}, for the
    categories that have none. Returns how many plugins were sorted."""
    added = 0
    for plugin_id, category in choices:
        if not plugin_id or not category:
            continue
        if category not in catalog["categories"]:
            catalog["categories"].append(category)
        entry = catalog["plugins"].setdefault(plugin_id, {})
        own = [str(name) for name in entry.get("categories") or []]
        if category not in own:
            entry["categories"] = sorted(own + [category])
            added += 1
    for category, icon in (icons or {}).items():
        if icon and category in catalog["categories"]:
            catalog["category_icons"].setdefault(category, icon)
    return added


def read_settings(config_dir: Path) -> dict:
    """All the present settings of Clean Panels, only read. "Export Config" makes
    a plain copy of this same file, so the user has no export to give us."""
    path = config_dir / CONFIG_NAME
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        for group in data[GROUPS_KEY]:
            if not isinstance(group["name"], str) or not isinstance(group["panels"], str):
                raise TypeError
        _plugin_ids(data)
    except FileNotFoundError:
        raise CleanPanelsError("Clean Panels has no saved settings yet: change one of its "
                               "groups, then try again") from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise CleanPanelsError("The settings of Clean Panels cannot be read: their format may "
                               "have changed. Nothing was written") from None
    return data


def without_tab(plugins: list[dict], offered: list[str], blender: str) -> list[str]:
    """One line per sorted plugin whose tab will not show, so that an empty group
    does not look like a bug. Nothing is switched on or off.

    plugins: [{"name", "categories", "hidden", "loaded", "fits", "update"}];
    offered: names of the plugins ready to install.
    """
    lines = []
    for plugin in plugins:
        if plugin["hidden"] or not plugin["categories"] or plugin["loaded"]:
            continue
        if plugin["fits"]:
            lines.append(f"{plugin['name']}: turned off in Blender")
            continue
        # "Easy Bevel 2" for "Easy Bevel": the same name and a number.
        after = [name for name in offered if name.lower().startswith(plugin["name"].lower() + " ")
                 and name[len(plugin["name"]):].strip().isdigit()]
        lines.append(f"{plugin['name']}: not made for Blender {blender}"
                     + (". Update it in AddonRing" if plugin["update"] else
                        f". You also have {after[0]}, ready to install" if after else ""))
    return lines


def with_hub_categories(data: dict, categories: list[str], icons: dict[str, str],
                        plugins: list[dict]) -> tuple[dict, list[str]]:
    """(the same settings with the categories of the hub, plugins left out).

    plugins: [{"id", "name", "categories", "has_tab", "ignored", "hidden"}]. Importing the file
    replaces every group, so all that the hub does not know is kept as it is:
    groups of Clean Panels only, plugins without a category here, order, icons.
    A plugin without a tab has nothing to filter: it is not added. What our list
    hides is not added either: an ignored plugin also leaves its
    groups, but a plugin of a repository that is not ticked stays where it is.
    """
    data = copy.deepcopy(data)
    groups, ids = data[GROUPS_KEY], _plugin_ids(data)
    found = {}
    for same in (lambda one, two: one.strip().lower() == two.lower(),
                 lambda one, two: _meaning(one) == _meaning(two)):
        for category in categories:
            for group in groups:
                if category not in found and same(group["name"], category) and not any(
                        group is other for other in found.values()):
                    found[category] = group
    for category, group in found.items():
        group["name"] = category
        group["icon"] = icons.get(category) or group.get("icon") or DEFAULT_ICON
    left_out = []
    for plugin in plugins:
        ignored = plugin.get("ignored")
        own = [] if ignored else [name for name in categories if name in plugin["categories"]]
        if not ignored and (plugin.get("hidden") or not own):
            continue
        names = {plugin["name"].lower()} | {name.lower() for name, plugin_id in ids.items()
                                            if plugin_id == plugin["id"]}
        present = [name for group in groups for name in group["panels"].split(",")
                   if name.strip().lower() in names]
        if ignored:
            for group in groups:
                group["panels"] = ",".join(name for name in group["panels"].split(",")
                                           if name.strip().lower() not in names)
            continue
        # A comma separates the plugins in that file: such a name cannot be added.
        if not present and (not plugin["has_tab"] or "," in plugin["name"]):
            left_out.append(plugin["name"])
            continue
        entry = present[0] if present else plugin["name"]
        for category in own:
            if category not in found:
                found[category] = {"icon": icons.get(category) or DEFAULT_ICON, "panels": "",
                                   "name": category, "show": False}
                groups.append(found[category])
        for category, group in found.items():
            listed = [name for name in group["panels"].split(",") if name.strip()]
            inside = any(name.strip().lower() in names for name in listed)
            if category in own and not inside:
                group["panels"] = ",".join(listed + [entry])
            elif category not in own and inside:
                group["panels"] = ",".join(name for name in listed
                                           if name.strip().lower() not in names)
    if len(groups) > MAX_GROUPS:
        raise CleanPanelsError(f"Clean Panels accepts {MAX_GROUPS} groups at most. "
                               "Nothing was written")
    return data, left_out


def output_path(chosen: Path) -> Path:
    """The file to write for a chosen name. The settings that Clean Panels is using
    are never written, nor a file that does not come from it."""
    path = chosen if chosen.suffix.lower() == ".json" else chosen.with_name(chosen.name + ".json")
    if CONFIG_NAME.lower() in (path.name.lower(), path.resolve().name.lower()):
        raise CleanPanelsError(f"{path.name} holds the settings Clean Panels is using: nothing "
                               "was written. Choose another name")
    if must_ask(path):
        try:
            groups = json.loads(path.read_text(encoding="utf-8"))[GROUPS_KEY]
        except (OSError, ValueError, KeyError, TypeError):
            groups = None
        if not isinstance(groups, list):
            raise CleanPanelsError(f"{path.name} already exists and is not a Clean Panels file: "
                                   "nothing was written. Choose another name")
    return path


def must_ask(path: Path) -> bool:
    """Another file than ours may be the user's backup: ask first."""
    return path.exists() and not path.name.endswith(OUTPUT_END)


def write_file(path: Path, data: dict) -> None:
    """Never half a file under the final name."""
    part = path.with_name(f".{path.name}.part")
    try:
        part.write_text(json.dumps(data, indent=4), encoding="utf-8")
        part.replace(path)
    except OSError as error:
        part.unlink(missing_ok=True)
        raise CleanPanelsError(f"The file cannot be written: {error.strerror}") from None
