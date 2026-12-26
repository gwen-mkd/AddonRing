"""Where the installed plugins come from, for the "Repositories" menu.

The list only shows the hub at first. The other sources are the repositories of
Blender, read again each time, and what comes with Blender itself. Ticking one
shows its installed plugins, to give them a category; Blender still takes care
of them. These boxes only filter the list: a repository is never switched off in
Blender, which would disable all its plugins.
Pure Python (no bpy).
"""
from .installed_scan import OWN_MAINTAINER

# The hub, Superhive, and every plugin installed by hand.
HUB = "hub"
BUILT_IN = "built-in"
# Our own plugins, usually loaded from their dev/ folder by Dev Loader.
OWN = OWN_MAINTAINER
# The name of the plugin: the hub takes plugins from anywhere.
HUB_NAME = "AddonRing"
BUILT_IN_NAME = "Built into Blender"
OWN_NAME = "Same author as AddonRing"
# Where Blender installs from disk, and AddonRing too: not a source by itself.
INSTALL_REPOSITORY = "user_default"
STATE_BUILT_IN = "Built-in"
STATE_DEV = "Dev"
STATE_INSTALLED = "Installed"


def repository_name(kind: str) -> str:
    """"extension (blender_org)" -> "blender_org" (folder of the repository)."""
    return kind[len("extension ("):-1] if kind.startswith("extension (") else ""


def source_of(plugin: dict, in_hub: bool, declared: dict[str, dict]) -> str:
    """HUB, BUILT_IN, OWN or the folder name of a repository of Blender.

    declared: {folder name: {"name", "directory", "remote", "official",
    "system"}}. A plugin the hub or
    Superhive also has stays with the hub: its updates are never hidden.
    """
    if plugin.get("kind") == BUILT_IN:
        return BUILT_IN
    if plugin.get("maintainer") == OWN_MAINTAINER:
        return OWN
    module = repository_name(plugin.get("kind", ""))
    if declared.get(module, {}).get("system"):
        return BUILT_IN
    if module == INSTALL_REPOSITORY or module not in declared:
        return HUB
    return HUB if in_hub and not declared[module]["official"] else module


def state_of(plugin: dict, source: str) -> str:
    """Word shown for a built-in add-on or one of our own plugins."""
    if source == BUILT_IN:
        return STATE_BUILT_IN
    return STATE_DEV if plugin.get("linked") else STATE_INSTALLED


def choices(rows: list[dict], shown: list[str], declared: dict[str, dict]) -> list[dict]:
    """Lines of the menu: {"key", "name", "count", "shown"}, the hub first."""
    counts: dict[str, int] = {}
    for row in rows:
        if not row["child"] and not row["ignored"]:
            counts[row["source"]] = counts.get(row["source"], 0) + 1
    names = {HUB: HUB_NAME}
    names.update((module, info["name"]) for module, info in sorted(
        declared.items(), key=lambda item: (not item[1]["official"], item[1]["name"].lower()))
        if module != INSTALL_REPOSITORY and not info.get("system"))
    if counts.get(OWN):
        names.setdefault(OWN, OWN_NAME)
    names[BUILT_IN] = BUILT_IN_NAME
    return [{"key": key, "name": name, "count": counts.get(key, 0), "shown": key in shown}
            for key, name in names.items()]
