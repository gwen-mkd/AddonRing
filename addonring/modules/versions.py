"""The "Versions" section of a plugin: every hub archive of it, installable or not.

Pure Python (no bpy): the operators only copy these rows into Blender
properties and act on the one the user picks, so the rules are unit-tested.
"""
from .hub_index import PACKAGE_EXTENSION, PACKAGE_LEGACY
from .version_compare import (
    compare_versions,
    fits_platform,
    format_blender_range,
    format_version,
    is_compatible,
    parse_version,
)

# Why an archive cannot be installed from the panel (empty = it can).
ISSUE_UNREADABLE = "No manifest or bl_info found: install by hand"
ISSUE_NESTED = "Zip inside a zip: install by hand"
ISSUE_LAYOUT = "Unusual folder layout in the zip: install by hand"
# Warnings shown in red; Install still works after a confirmation.
PROBLEM_BLENDER = "Not for this Blender"
PROBLEM_PLATFORM = "Other platform"


def install_issue(entry: dict) -> str:
    """Why this hub archive cannot be installed by Blender as it is, or "".

    Blender reads an extension manifest at the zip root or in one folder,
    and installs a legacy add-on from "<folder>/__init__.py" (a loose
    __init__.py at the root would be spread into the add-ons folder).
    """
    package = entry.get("package")
    if package not in (PACKAGE_EXTENSION, PACKAGE_LEGACY):
        return ISSUE_UNREADABLE
    if entry.get("nested"):
        return ISSUE_NESTED
    depth = entry.get("member_depth", -1)
    if package == PACKAGE_EXTENSION and depth not in (0, 1):
        return ISSUE_LAYOUT
    if package == PACKAGE_LEGACY and depth != 1:
        return ISSUE_LAYOUT
    return ""


def version_problem(entry: dict, blender_version, platform: str | None) -> str:
    """Red warning for an archive that does not fit this Blender or platform."""
    # No Blender version known (pure tests, or a report built outside Blender).
    if blender_version is not None and is_compatible(
            blender_version, entry.get("blender_min"), entry.get("blender_max")) is False:
        return PROBLEM_BLENDER
    if not fits_platform(entry, platform):
        return PROBLEM_PLATFORM
    return ""


def sort_key(entry: dict):
    parsed = parse_version(entry.get("version"))
    # Unreadable versions last, then by file name for a stable order.
    return (parsed is not None, parsed or (), entry.get("relative_path") or entry["filename"])


def build_version_rows(entries: list[dict], installed_version, blender_version,
                       platform: str | None) -> list[dict]:
    """One row per hub archive, newest first.

    "installed" marks archives holding the installed version (several
    files when the hub keeps one per platform).
    """
    rows = []
    for entry in sorted(entries, key=sort_key, reverse=True):
        platforms = entry.get("platforms") or []
        rows.append({
            "hub_file": entry.get("relative_path") or entry["filename"],
            "version": format_version(entry.get("version")),
            "blender_range": format_blender_range(entry.get("blender_min"),
                                                  entry.get("blender_max")),
            "platforms": ", ".join(platforms) if platforms else "any",
            "size": entry.get("size", 0),
            "package": entry.get("package") or "",
            "module": entry.get("id") or "",
            "has_compiled": bool(entry.get("has_compiled")),
            "problem": version_problem(entry, blender_version, platform),
            "issue": install_issue(entry),
            "installed": installed_version is not None
            and compare_versions(installed_version, entry.get("version")) == 0,
        })
    return rows
