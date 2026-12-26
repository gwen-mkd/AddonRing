"""What a Superhive file is, from its name: plugin, course, asset...; its
series, system and Blender range; and where it goes once downloaded.

Decided on 17/12: ignored products are never read again; a file is
never called a course or an asset because of one word in a zip name.
Pure Python (no bpy).
"""
import functools
import re
from datetime import date
from pathlib import PurePosixPath

from . import hub_catalog

# Folder for files whose product has no slug (same name as the migration).
UNSORTED_FOLDER = "__A_TRIER"
# Superhive slugs are web data: only a plain name may become a folder, or a
# crafted "../x" or "/x" would write outside the hub (audit 24/12). Same
# rule as tools/migrate_hub_layout.py; anything else goes to __A_TRIER/.
SAFE_SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
VIDEO_SUFFIXES = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v"}
COURSE_WORDS = ("course", "tutorial", "training", "lesson", "masterclass", "formation")
ADDON_SUFFIXES = {".zip", ".blendeext", ".py"}
# Several big files that are not add-on archives: video chapters, projects.
BIG_FILE_BYTES = 100 * 1024 * 1024
BIG_FILES_FOR_COURSE = 3


# 17/12: one plugin has 55 files on Superhive, one per release.
# Only the 3 most recent of each series and platform are offered; older
# ones are neither offered nor checked (files already on disk stay).
LATEST_PER_SERIES = 3
# Intel Macs are a variant of their own ("tool_mac", "tool_macIntel").
_PLATFORMS = (("windows", "win"), ("win", "win"), ("win64", "win"), ("macintel", "mac-intel"),
              ("macos", "mac"), ("osx", "mac"), ("mac", "mac"), ("darwin", "mac"),
              ("linux", "linux"))
# Words that name a platform, an architecture or a Blender target, not the file.
_NOISE_WORDS = {"windows", "win", "win64", "macintel", "macos", "osx", "mac", "darwin", "linux",
                "x64",
                "x86", "arm64",
                "aarch64", "blender", "b3d", "for", "v", "version", "ver"}


def file_platform(filename: str) -> str:
    """"linux", "win", "mac", or "" for a file that names no platform."""
    words = re.split(r"[^a-z0-9]+", filename.lower())
    for token, platform in _PLATFORMS:
        if token in words:
            return platform
    return ""


@functools.lru_cache(maxsize=8192)
def file_series(filename: str) -> str:
    """What a file is, without its version, platform or Blender target:
    "HairClump_v1.9.13.zip" and "HairClump_v1_9_14.zip" are one series,
    "Hair_Shape_Key_v6.8.zip" another."""
    stem = PurePosixPath(filename).stem.lower()
    words = [word for word in re.split(r"[^a-z0-9]+", stem) if word]
    words = [re.sub(r"\d+", "", word) for word in words if word not in _NOISE_WORDS]
    return "".join(word for word in words if word and word not in _NOISE_WORDS)


def latest_ids(files: list[dict], keep: int = LATEST_PER_SERIES) -> set:
    """Ids of the `keep` most recent files of each series and platform.

    Superhive file ids grow with each upload (checked on 17/12 with four
    products), so the highest ids are the newest files, whatever their names say.
    """
    groups: dict[tuple, list] = {}
    for file in files:
        key = (file_series(file["filename"]), file_platform(file["filename"]))
        groups.setdefault(key, []).append(file)
    kept = set()
    for group in groups.values():
        newest = sorted(group, key=lambda file: file["id"], reverse=True)[:keep]
        kept.update(file["id"] for file in newest)
    return kept


def course_reasons(name: str, files: list[dict]) -> list[str]:
    """Why a product looks like a course (empty = it does not)."""
    reasons = []
    names = [name] + [file["filename"] for file in files]
    words = [word for word in COURSE_WORDS if any(word in text.lower() for text in names)]
    if words:
        reasons.append(f"name contains '{words[0]}'")
    if any(PurePosixPath(file["filename"]).suffix.lower() in VIDEO_SUFFIXES for file in files):
        reasons.append("video files")
    big = [file for file in files
           if PurePosixPath(file["filename"]).suffix.lower() not in ADDON_SUFFIXES
           and (file.get("size") or 0) >= BIG_FILE_BYTES]
    if len(big) >= BIG_FILES_FOR_COURSE:
        reasons.append(f"{len(big)} large non add-on files")
    return reasons


# 17/12: only plugins go into the hub. Everything else (courses, assets,
# other files) is downloaded by hand, into a folder picked each time.
KIND_PLUGIN = "plugin"
KIND_COURSE = "course"
KIND_ASSET = "asset"
KIND_OTHER = "other"
# Add-on extras installed by hand (e.g. AI modules): signalled,
# never automated.
KIND_EXTRA = "extra"
PLUGIN_SUFFIXES = {".zip", ".py"}
ASSET_SUFFIXES = {".blend", ".blend1", ".hgpack", ".scatpack", ".vdb", ".hdr", ".exr", ".png",
                  ".jpg", ".jpeg", ".tif", ".tiff", ".tga", ".webp", ".fbx", ".obj", ".abc",
                  ".usd", ".usdz", ".glb", ".gltf"}
# Words in a zip name that say it is not an add-on: only used to decide
# whether a product with videos is a course, never to label the file.
ANNEX_WORDS = {"asset", "assets", "texture", "textures", "project", "projects", "files", "scene",
               "scenes", "demo", "demos", "tutorial", "tutorials", "course", "lesson", "video",
               "videos", "hdri", "hdris", "material", "materials",
               "preset", "presets", "volume", "vdb", "vdbs", "sample", "samples", "example",
               "examples", "pack"}
EXTRA_WORDS = {"ai", "library", "libraries", "extra", "extras", "data"}


def file_kind(filename: str, product_type: str = "", course_like: bool = False) -> str:
    """plugin / course / asset / extra / other for one Superhive file.

    product_type: type the user gave the product in catalog.json ("plugin",
    "asset", "doc" or ""); course_like: the product looks like a course.
    A .zip or .py is never an asset or a course because of a word in its
    name ("asset_manager.zip", 17/12):
    only the user's type, the course decision and the add-on extra hints
    (AI, library, data) change it. After a download the archive itself is read.
    """
    suffix = PurePosixPath(filename).suffix.lower()
    words = set(re.split(r"[^a-z0-9]+", PurePosixPath(filename).stem.lower()))
    if suffix in VIDEO_SUFFIXES:
        return KIND_COURSE
    if suffix in ASSET_SUFFIXES:
        return KIND_ASSET
    if suffix not in PLUGIN_SUFFIXES:
        return KIND_OTHER
    if product_type == "asset":
        return KIND_ASSET
    if product_type == "doc":
        return KIND_OTHER
    if words & EXTRA_WORDS:
        return KIND_EXTRA
    if course_like and product_type != "plugin":
        return KIND_COURSE
    return KIND_PLUGIN


def looks_like_addon(filename: str) -> bool:
    """A zip whose name does not say "project files", "assets"...: enough
    to tell that a product with videos still holds an add-on, and so
    is not a course (a course may only have a project zip)."""
    words = set(re.split(r"[^a-z0-9]+", PurePosixPath(filename).stem.lower()))
    return (PurePosixPath(filename).suffix.lower() in PLUGIN_SUFFIXES
            and not words & (ANNEX_WORDS | EXTRA_WORDS))


_AND_HIGHER = re.compile(r"blender\s*(\d+(?:\.\d+)*)\s*(?:and|or)\s*(?:higher|newer|later|above)"
                         r"|blender\s*(\d+(?:\.\d+)*)\s*\+", re.IGNORECASE)
_RANGE = re.compile(r"blender\s*(\d+(?:\.\d+)*)\s*[-–]\s*(\d+(?:\.\d+)*)", re.IGNORECASE)


def _numbers(text: str) -> tuple:
    return tuple(int(part) for part in text.split("."))


def blender_range(version_title: str) -> tuple:
    """(min, max) Blender versions named in a Superhive version title, as
    tuples or None: "for Blender 5.3 and higher" -> ((5, 3), None);
    "(Blender 4.5 - 5.3)" -> ((4, 5), (5, 3)), max included."""
    found = _RANGE.search(version_title or "")
    if found:
        return _numbers(found.group(1)), _numbers(found.group(2))
    found = _AND_HIGHER.search(version_title or "")
    if found:
        return _numbers(found.group(1) or found.group(2)), None
    return None, None


def fits_blender(blender_version, low, high) -> bool:
    """True when the running Blender is inside [low, high] (by as many
    numbers as each bound gives: 5.3 means any 5.3.x)."""
    if not blender_version:
        return True
    current = tuple(blender_version)
    if low and current[:len(low)] < low:
        return False
    return not (high and current[:len(high)] > high)


STALE_DAYS = 365


def update_notes(last_update: str, no_longer_sold: bool, today: str) -> list[str]:
    """Short warnings for a product: "No longer sold", "No update for over a
    year" (dates "YYYY-MM-DD"; nothing when the date is unknown)."""
    notes = ["No longer sold"] if no_longer_sold else []
    try:
        age = (date.fromisoformat(today) - date.fromisoformat(last_update)).days
    except (TypeError, ValueError):
        return notes
    if age > STALE_DAYS:
        notes.append("No update for over a year")
    return notes


def destination_folder(slug: str, root):
    """<root>/<slug>/, one folder per product, or __A_TRIER/ without a usable slug.
    Same rule in the hub and in the courses folder."""
    return root / (slug if slug and SAFE_SLUG.match(slug) else UNSORTED_FOLDER)


def is_for_courses(filename: str, course: bool) -> bool:
    """Courses and videos never go into the hub, they are too heavy."""
    return course or PurePosixPath(filename).suffix.lower() in VIDEO_SUFFIXES


def record_purchases(catalog: dict, purchases: list[dict], seen_at: str) -> None:
    """Every purchased product seen by this sync goes into catalog.json,
    downloaded or not: the first step of a mirror of the shop."""
    for item in purchases:
        slug = item.get("product_slug") or ""
        hub_catalog.record_purchase(catalog, slug, item.get("name", ""),
                                    item["id"], item.get("files", []),
                                    item.get("creator_slug", ""), seen_at)
        if slug and item.get("download_state"):
            catalog["products"][slug]["download_state"] = item["download_state"]
        # Last update and "no longer sold", from the product page.
        if slug and "no_longer_sold" in item:
            catalog["products"][slug].update(last_update=item.get("last_update", ""),
                                             no_longer_sold=bool(item["no_longer_sold"]),
                                             checked_at=seen_at)
