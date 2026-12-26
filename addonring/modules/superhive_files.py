"""Files of a Superhive product that are not in the hub yet, as remembered in
catalog.json by the last Refresh: which one is for this Blender and system.

Superhive gives a file name, sometimes a version title, never the manifest:
version and Blender range are read from those texts, so they are hints. The
archive itself is read after the download, before anything is installed.
Pure Python (no bpy).
"""
import re

from . import hub_catalog, sync_plan
from .version_compare import parse_version

# sync_plan.file_platform() names -> hub_index platform families.
OTHER_SYSTEM = "Other system"
PLATFORMS = {"win": "windows", "mac": "macos", "mac-intel": "macos", "linux": "linux"}
_NUMBER = r"(\d+)[._](\d+)(?:[._]\d+)*"
# "blender_5_3_1", "for_b3d_5.0+", "Blender5.2", "for 5.2+", "5.2+".
_BLENDER = re.compile(rf"(?:(?:blender|b3d)[\s_\-]*v?[\s_]*|\bfor[\s_]+){_NUMBER}\+?"
                      rf"|(?<![\d.]){_NUMBER}\+", re.IGNORECASE)
_RANGE = re.compile(r"(?<![\d.])(\d)\.(\d+)\s*-\s*(\d)\.(\d+)(?!\.?\d)")
# One separator per version: "some_tool2-2.0.2" is 2.0.2, not 2-2.0.2.
_VERSIONS = tuple(re.compile(rf"(?<!\d)(\d{{1,4}}(?:{mark}\d{{1,4}})+)(?!\d)")
                  for mark in (r"\.", "_", "-"))


# Words that change from one release to the next without making another plugin.
_RELEASE_WORDS = re.compile(r"addon|extension|release|preview|stable|beta|alpha")
_UNFINISHED = re.compile(r"(?<![a-z])(?:beta|alpha|rc)\d*(?![a-z])", re.IGNORECASE)


def loose_series(filename: str) -> str:
    """sync_plan.file_series() without those words, to link two releases:
    "Tree_V6.2_blender_5.2" and "Tree_V6.3Addon_Blender_5.3+"."""
    return _RELEASE_WORDS.sub("", sync_plan.file_series(filename))


def blender_hint(filename: str) -> tuple:
    """(min, max) Blender versions a file name speaks of, or None for each."""
    found = _RANGE.search(filename)
    if found:
        low_major, low_minor, high_major, high_minor = map(int, found.groups())
        return (low_major, low_minor), (high_major, high_minor)
    found = _BLENDER.search(filename)
    if not found:
        return None, None
    numbers = [int(part) for part in found.groups() if part is not None]
    return (numbers[0], numbers[1]), None


def version_in_name(filename: str) -> str:
    """"bevel_v_0_5_8_b3d_5_3.zip" -> "0.5.8", "" when unsure."""
    text = _BLENDER.sub(" ", _RANGE.sub(" ", filename.rpartition(".")[0]))
    for pattern in _VERSIONS:
        found = pattern.search(text)
        if found:
            return re.sub(r"[_-]", ".", found.group(1))
    return ""


def _current_purchase(files: list[dict]) -> list[dict]:
    """A product bought twice (Tool, Tool2): only the newest purchase."""
    newest = max(files, key=lambda file: file["id"])["order_item_id"]
    return [file for file in files if file["order_item_id"] == newest]


def _entry(file: dict, blender_version, platform: str | None) -> dict:
    family = PLATFORMS.get(sync_plan.file_platform(file["filename"]), "")
    low, high = sync_plan.blender_range(file.get("version_title", ""))
    if low is None:
        low, high = blender_hint(file["filename"])
    problem = ""
    if not sync_plan.fits_blender(blender_version, low, high):
        problem = f"Needs Blender {'.'.join(map(str, low))}"
        problem += f" to {'.'.join(map(str, high))}" if high else " or newer"
    elif family and platform and family != platform:
        problem = OTHER_SYSTEM
    return {"file_id": file["id"], "order_item_id": file["order_item_id"],
            "filename": file["filename"], "size_text": file.get("size_text", ""),
            "version_title": file.get("version_title", ""),
            "blender_min": ".".join(map(str, low)) if low else "",
            "series": loose_series(file["filename"]),
            "unfinished": bool(_UNFINISHED.search(file["filename"])),
            "platforms": [family] if family else [],
            "intel_mac": sync_plan.file_platform(file["filename"]) == "mac-intel",
            "version": version_in_name(file["filename"]), "problem": problem}


def plugin_files(catalog: dict, slug: str, present_ids: set, present_names: set,
                 blender_version, platform: str | None) -> list[dict]:
    """Plugin files of a product still to download, newest first.

    Only the 3 most recent of each series and system, as before.
    Files of the other systems are there too: they can be kept in the hub.
    """
    known = [dict(file, id=file["file_id"]) for file in hub_catalog.product_files(catalog, slug)
             if file.get("file_id") is not None and file.get("filename")]
    if not known:
        return []
    product_type = hub_catalog.product_type(catalog, slug)
    known = [file for file in _current_purchase(known)
             if sync_plan.file_kind(file["filename"], product_type) == sync_plan.KIND_PLUGIN]
    recent = sync_plan.latest_ids(known)
    entries = [_entry(file, blender_version, platform) for file in known if file["id"] in recent]
    return sorted((entry for entry in entries
                   if entry["file_id"] not in present_ids
                   and entry["filename"] not in present_names),
                  key=lambda entry: entry["file_id"], reverse=True)


def _natural(filename: str) -> list:
    """"Lesson 2" before "Lesson 10"."""
    return [(0, int(part), "") if part.isdigit() else (1, 0, part)
            for part in re.split(r"(\d+)", filename.lower()) if part]


def for_choosing(files: list[dict], slug: str, lessons: bool = False) -> list[dict]:
    """The files in the order of the "Download files" window:
    newest version at the top. Each family of files is kept together, because
    their numbers have nothing in common ("tool_data_1.23", "tool_3.79"),
    the plugin itself first. The files without a version, and lessons, come after
    by name: a course starts with its first video.
    """
    name = re.sub(r"[^a-z]", "", slug.lower())
    families: dict[str, list] = {}
    others = []
    for file in files:
        if (lessons or not file["filename"].lower().endswith(".zip")
                or not version_in_name(file["filename"])):
            others.append(file)
        else:
            families.setdefault(loose_series(file["filename"]), []).append(file)

    def number(file):
        return file.get("file_id") or 0
    ordered = []
    for _series, members in sorted(families.items(), key=lambda family: (
            family[0] != name, -max(map(number, family[1])))):
        members.sort(key=lambda file: (parse_version(version_in_name(file["filename"])),
                                       number(file)), reverse=True)
        members.sort(key=lambda file: sync_plan.file_platform(file["filename"]) or "")
        ordered += members
    return ordered + sorted(others, key=lambda file: _natural(file["filename"]))
