"""Read the local plugin hub: one folder of .zip files plus hub.json.

Nothing here touches the network. The real version and Blender range of
each file come from the manifest (or bl_info) inside the archive, because
the file names are unreliable ("Some Tool 3D v4.7.4.zip" was read as
"7.4" by an old tool).
Pure Python (no bpy).
"""
import io
import json
import re
import zipfile
from pathlib import PurePosixPath, Path

from .installed_scan import (
    MANIFEST_JSON,
    MANIFEST_TOML,
    parse_bl_info_text,
    parse_manifest_bytes,
    record_from_bl_info,
    record_from_manifest,
)

HUB_MANIFEST_NAME = "hub.json"
# 17/12: one folder per product, config files kept apart in __CONFIG/
# so they are not lost among the purchases. Old flat hubs still work.
CONFIG_DIR_NAME = "__CONFIG"
ARCHIVE_SUFFIXES = (".zip", ".blendeext")
# Decided on 17/12: a file above 20 MB is only flagged as
# "maybe not a plugin"; the user decides by hand.
LARGE_FILE_BYTES = 20 * 1024 * 1024
# A manifest or __init__.py bigger than this is not something we parse.
MAX_MEMBER_BYTES = 2 * 1024 * 1024
# Some sellers ship the real add-on as a zip inside the zip;
# we open one level of nesting, within this size.
MAX_NESTED_ZIP_BYTES = 200 * 1024 * 1024
# macOS adds "__MACOSX/._blender_manifest.toml" junk copies to some zips.
IGNORED_FOLDER = "__MACOSX"

# A non-plugin archive holding only these files is a doc; anything else
# (.blend, textures, libraries...) is an asset. the user can correct it by hand.
DOC_SUFFIXES = {".pdf", ".txt", ".md", ".html", ".htm", ".rtf", ".doc", ".docx",
                ".odt", ".url", ".epub"}
# How a plugin archive installs: Blender extension or legacy add-on.
PACKAGE_EXTENSION = "extension"
PACKAGE_LEGACY = "legacy"
# Compiled code and wheels cannot be unloaded by Python: once loaded,
# replacing them needs a Blender restart.
COMPILED_SUFFIXES = {".so", ".pyd", ".dll", ".dylib", ".whl"}
TYPE_PLUGIN = "plugin"
TYPE_ASSET = "asset"
TYPE_DOC = "doc"

# Platform words found in manifests ("linux-x64") and file names
# ("some-tool-3.0.6-macos.zip"), grouped by family.
PLATFORM_WORDS = {
    "linux": {"linux"},
    "macos": {"macos", "macosx", "mac", "osx", "darwin"},
    "windows": {"windows", "win", "win32", "win64"},
}

# Archives already read, keyed by (path, size, mtime): the list can be
# pressed often and re-opening 40+ zips each time is wasted work.
_archive_cache: dict[tuple[str, int, float], dict] = {}


def config_file(hub_dir: Path, name: str) -> Path:
    """A config file in __CONFIG/, or at the hub root for a flat hub."""
    inside = hub_dir / CONFIG_DIR_NAME / name
    return inside if inside.is_file() else hub_dir / name


def load_hub_metadata(hub_dir: Path) -> dict[str, dict]:
    """Entries of hub.json keyed by file name; empty when missing or broken."""
    manifest_path = config_file(hub_dir, HUB_MANIFEST_NAME)
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}
    plugins = data.get("plugins") if isinstance(data, dict) else None
    return plugins if isinstance(plugins, dict) else {}


def entry_file(hub_dir: Path, key: str, entry: dict) -> Path | None:
    """Where a hub.json entry says its file is: in the hub (relative_path,
    or the key for old flat entries), or outside it (downloaded_to,
    moved_out for the 17/12 course moves)."""
    if not isinstance(entry, dict):
        return None
    outside = entry.get("downloaded_to") or entry.get("moved_out")
    if outside:
        return Path(str(outside))
    relative = entry.get("relative_path") or (key if ":" not in key else "")
    return hub_dir / relative if relative else None


def present_file_ids(hub_dir: Path, metadata: dict) -> set:
    """Superhive file ids whose file is still on disk.

    Files the user deleted by hand (e.g. the courses, 17/12) keep their hub.json
    entry as history, but count as not downloaded in the fiche, so
    "Download files..." offers them again. The list offers them
    again too.
    """
    present = set()
    for key, entry in metadata.items():
        if not isinstance(entry, dict) or entry.get("file_id") is None:
            continue
        path = entry_file(hub_dir, key, entry)
        try:
            if path is not None and path.is_file():
                present.add(entry["file_id"])
        except OSError:
            continue  # Unreadable folder (unplugged drive...): not present.
    return present


def _depth(member_name: str) -> int:
    return len(PurePosixPath(member_name).parts)


def _shallowest(names: list[str], file_name: str) -> str | None:
    matches = [name for name in names if PurePosixPath(name).name == file_name]
    return min(matches, key=_depth) if matches else None


def _read_member(archive: zipfile.ZipFile, name: str) -> bytes | None:
    if archive.getinfo(name).file_size > MAX_MEMBER_BYTES:
        return None
    return archive.read(name)


def platform_families(words) -> list[str]:
    """Platform families named by manifest values or file-name words."""
    tokens = set()
    for word in words:
        tokens.update(re.split(r"[^a-z0-9]+", str(word).lower()))
        tokens.update(re.split(r"[^a-z]+", str(word).lower()))
    return sorted(family for family, names in PLATFORM_WORDS.items() if tokens & names)


def guess_item_type(is_plugin: bool, member_suffixes: set[str]) -> str:
    """plugin / doc / asset, from what the archive holds."""
    if is_plugin:
        return TYPE_PLUGIN
    if member_suffixes and member_suffixes <= DOC_SUFFIXES:
        return TYPE_DOC
    return TYPE_ASSET


def _useful_names(archive: zipfile.ZipFile) -> list[str]:
    return [name for name in archive.namelist()
            if not name.endswith("/") and IGNORED_FOLDER not in PurePosixPath(name).parts]


def _record_from_nested_zip(archive: zipfile.ZipFile, fallback_id: str) -> dict | None:
    nested = sorted((name for name in _useful_names(archive) if name.lower().endswith(".zip")),
                    key=_depth)
    for member in nested:
        if archive.getinfo(member).file_size > MAX_NESTED_ZIP_BYTES:
            continue
        try:
            with zipfile.ZipFile(io.BytesIO(archive.read(member))) as inner:
                record = _record_from_archive(inner, fallback_id, allow_nested=False)
        except zipfile.BadZipFile:
            continue
        if record is not None:
            # Blender cannot install a zip inside a zip: the user does it by hand.
            record["nested"] = True
            return record
    return None


def _record_from_archive(archive: zipfile.ZipFile, fallback_id: str,
                         allow_nested: bool = True) -> dict | None:
    """Plugin record from the shallowest manifest, else the shallowest bl_info,
    else from a zip nested one level down."""
    names = _useful_names(archive)
    for file_name, is_toml in ((MANIFEST_TOML, True), (MANIFEST_JSON, False)):
        member = _shallowest(names, file_name)
        data = _read_member(archive, member) if member else None
        manifest = parse_manifest_bytes(data, is_toml) if data else None
        if manifest is not None:
            record = record_from_manifest(manifest, fallback_id)
            platforms = manifest.get("platforms")
            record["manifest_platforms"] = platforms if isinstance(platforms, list) else []
            # How to install it: Blender wants the manifest at the zip root
            # or in one folder (see versions.install_issue).
            record.update(package=PACKAGE_EXTENSION, member_depth=_depth(member) - 1)
            return record
    init_files = sorted((n for n in names if PurePosixPath(n).name == "__init__.py"),
                        key=_depth)
    for member in init_files:
        data = _read_member(archive, member)
        info = parse_bl_info_text(data.decode("utf-8", errors="replace")) if data else None
        if info is not None:
            folder = PurePosixPath(member).parent.name or fallback_id
            record = record_from_bl_info(info, folder)
            record.update(package=PACKAGE_LEGACY, member_depth=_depth(member) - 1)
            return record
    return _record_from_nested_zip(archive, fallback_id) if allow_nested else None


def read_archive(path: Path) -> dict:
    """{"record": plugin record or None, "suffixes": file suffixes inside}."""
    stat = path.stat()
    key = (str(path), stat.st_size, stat.st_mtime)
    if key not in _archive_cache:
        try:
            with zipfile.ZipFile(path) as archive:
                suffixes = {PurePosixPath(name).suffix.lower()
                            for name in _useful_names(archive)}
                record = _record_from_archive(archive, path.stem)
        except Exception:  # noqa: BLE001 - password, unknown compression, damage...
            # One bad archive must not hide all the others (audit 25/12).
            record, suffixes = None, set()
        _archive_cache[key] = {"record": record, "suffixes": suffixes}
    return _archive_cache[key]


def is_damaged(path: Path) -> bool:
    """True when a file inside cannot be read in full: said before Blender
    removes the installed version (audit 26/12)."""
    try:
        with zipfile.ZipFile(path) as archive:
            return archive.testzip() is not None
    except Exception:  # noqa: BLE001 - password, unknown compression, damage...
        return True


def _content(folder: Path) -> list[Path]:
    """What is in the folder; nothing when it may not be read."""
    try:
        return list(folder.iterdir())
    except OSError:
        return []


def hub_archives(hub_dir: Path) -> list[Path]:
    """Archives at the hub root and in each first-level folder but __CONFIG."""
    candidates = []
    for path in _content(hub_dir):
        if path.name.startswith("."):
            continue
        if path.is_file():
            candidates.append(path)
        elif path.is_dir() and path.name != CONFIG_DIR_NAME:
            candidates.extend(child for child in _content(path) if child.is_file())
    return [path for path in candidates if path.suffix.lower() in ARCHIVE_SUFFIXES]


def _metadata_for(metadata: dict[str, dict], relative_path: str, filename: str) -> dict:
    """hub.json entry by relative_path first (two products may share a file
    name), then by file name (hub.json is keyed by name)."""
    for entry in metadata.values():
        if isinstance(entry, dict) and entry.get("relative_path") == relative_path:
            return entry
    entry = metadata.get(filename, {})
    return entry if isinstance(entry, dict) else {}


def scan_hub(hub_dir: Path) -> list[dict]:
    """Every archive of the hub, plugin or not, sorted by file name.

    Each entry has: filename, relative_path (key used by catalog.json),
    product_dir ("" at the root), size, large, is_plugin, guessed_type,
    has_compiled, platforms (empty = no platform named, i.e. any), id, name,
    version, blender_min, blender_max, package / member_depth / nested for
    plugins, and the hub.json fields title / product_slug.
    """
    if not hub_dir.is_dir():
        return []
    metadata = load_hub_metadata(hub_dir)
    entries = []
    for path in sorted(hub_archives(hub_dir),
                       key=lambda item: (item.name.lower(), item.parent.name)):
        try:
            content, size = read_archive(path), path.stat().st_size
        except OSError:
            continue  # Deleted meanwhile, or not readable.
        record = dict(content["record"]) if content["record"] else None
        relative_path = path.relative_to(hub_dir).as_posix()
        meta = _metadata_for(metadata, relative_path, path.name)
        manifest_platforms = record.pop("manifest_platforms", []) if record else []
        entry = {
            "filename": path.name,
            "relative_path": relative_path,
            "product_dir": "" if path.parent == hub_dir else path.parent.name,
            "size": size,
            "large": size > LARGE_FILE_BYTES,
            "is_plugin": record is not None,
            "guessed_type": guess_item_type(record is not None, content["suffixes"]),
            "has_compiled": bool(content["suffixes"] & COMPILED_SUFFIXES),
            # The manifest is trusted first; the file name is the fallback.
            "platforms": platform_families(manifest_platforms) or platform_families([path.stem]),
            # Superhive product title, used for matching with mapping.json.
            "title": meta.get("name") or "",
            "product_slug": meta.get("product_slug") or "",
        }
        entry.update(record or {"id": "", "name": path.stem, "version": None,
                                "blender_min": None, "blender_max": None})
        # The manifest first; the Blender version Superhive gave the file second.
        if not entry.get("blender_min") and meta.get("superhive_blender_min"):
            entry["blender_min"] = str(meta["superhive_blender_min"])
        entries.append(entry)
    return entries
