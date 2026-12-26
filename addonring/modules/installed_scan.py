"""List the add-ons and extensions installed in a Blender install.

Taken from the old update tool (Blender_Mise a jour/dev/detect_versions.py).
Pure Python (no bpy): the operator passes the folders Blender reports, so
the scan can be tested on a mock install.
"""
import ast
import json
import tomllib
from pathlib import Path

from . import trial
from .version_compare import format_version

MANIFEST_TOML = "blender_manifest.toml"
# Old extensions (before Blender 4.2 settled on TOML) may ship JSON.
MANIFEST_JSON = "blender_manifest.json"
BL_INFO_NAME = "bl_info"
OWN_MAINTAINER = "blender_dev"  # our own plugins: shown on demand, never updated by the hub


def parse_bl_info_text(text: str) -> dict | None:
    """Read the bl_info dict of a legacy add-on without running its code.

    literal_eval only accepts literals, so a hostile __init__.py cannot
    execute anything here.
    """
    start = text.find(BL_INFO_NAME)
    brace = text.find("{", start) if start != -1 else -1
    if brace == -1:
        return None
    depth = 0
    for index in range(brace, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                try:
                    info = ast.literal_eval(text[brace:index + 1])
                except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
                    return None
                return info if isinstance(info, dict) else None
    return None


def parse_manifest_bytes(data: bytes, is_toml: bool) -> dict | None:
    """Parse a TOML or JSON extension manifest; None when unreadable."""
    try:
        if is_toml:
            return tomllib.loads(data.decode("utf-8"))
        parsed = json.loads(data.decode("utf-8"))
        return parsed if isinstance(parsed, dict) else None
    except (ValueError, RecursionError):  # TOML, JSON and Unicode errors are ValueErrors
        return None


def record_from_manifest(manifest: dict, fallback_id: str) -> dict:
    """Common record built from an extension manifest."""
    return {
        "id": str(manifest.get("id") or fallback_id),
        "name": str(manifest.get("name") or fallback_id),
        "version": manifest.get("version"),
        # Old JSON manifests used "blender" instead of "blender_version_min".
        "blender_min": manifest.get("blender_version_min") or manifest.get("blender"),
        "blender_max": manifest.get("blender_version_max"),
        "maintainer": str(manifest.get("maintainer") or ""),
    }


def record_from_bl_info(info: dict, fallback_id: str) -> dict:
    """Common record built from a legacy bl_info (no maximum Blender version)."""
    return {
        "id": fallback_id,
        "name": str(info.get("name") or fallback_id),
        "version": info.get("version"),
        "blender_min": info.get("blender"),
        "blender_max": None,
    }


def _unreadable_record(folder: Path, kind: str) -> dict:
    return {"id": folder.name, "name": folder.name, "version": None,
            "blender_min": None, "blender_max": None,
            "kind": kind, "readable": False, "path": str(folder)}


def _read(path: Path) -> bytes:
    """Empty when the file is missing or may not be read: that plugin is shown as
    unreadable, the others are listed."""
    try:
        return path.read_bytes()
    except OSError:
        return b""


def _folders(parent: Path) -> list[Path]:
    try:
        return sorted(folder for folder in parent.iterdir() if folder.is_dir())
    except OSError:
        return []


def scan_legacy_addons(addons_dir: Path) -> list[dict]:
    """Legacy add-ons: <addons_dir>/<name>/__init__.py with a bl_info."""
    results = []
    if not addons_dir or not addons_dir.is_dir():
        return results
    for folder in _folders(addons_dir):
        if folder.name.startswith((".", "__")):
            continue
        info = parse_bl_info_text(_read(folder / "__init__.py").decode("utf-8", "replace"))
        if info is None:
            results.append(_unreadable_record(folder, "add-on"))
            continue
        record = record_from_bl_info(info, folder.name)
        record.update(kind="add-on", readable=True, path=str(folder))
        results.append(record)
    return results


def _read_folder_manifest(folder: Path) -> dict | None:
    for file_name, is_toml in ((MANIFEST_TOML, True), (MANIFEST_JSON, False)):
        data = _read(folder / file_name)
        manifest = parse_manifest_bytes(data, is_toml) if data else None
        if manifest is not None:
            return manifest
    return None


def extension_version(folder: Path) -> str:
    """Version in the manifest of an installed extension, "" without one."""
    return str((_read_folder_manifest(folder) or {}).get("version") or "")


def legacy_version(folder: Path) -> str:
    """Version in the bl_info of an installed legacy add-on, "" without one."""
    info = parse_bl_info_text(_read(folder / "__init__.py").decode("utf-8", "replace"))
    version = (info or {}).get("version")
    return format_version(version) if version else ""


def scan_extensions(extensions_root: Path) -> list[dict]:
    """Extensions: <extensions_root>/<repository>/<extension>/.

    Repositories without any extension folder (e.g. one holding only a
    preferences.json) simply add nothing.
    """
    results = []
    if not extensions_root or not extensions_root.is_dir():
        return results
    for repository in _folders(extensions_root):
        if repository.name.startswith("."):
            continue
        for folder in _folders(repository):
            if folder.name.startswith((".", "__")):
                continue
            kind = f"extension ({repository.name})"
            manifest = _read_folder_manifest(folder)
            if manifest is None:
                results.append(_unreadable_record(folder, kind))
                continue
            record = record_from_manifest(manifest, folder.name)
            record.update(kind=kind, readable=True, path=str(folder), linked=folder.is_symlink(),
                          platforms=manifest.get("platforms"),
                          trial_supported=trial.is_supported(folder),
                          on_trial=trial.is_on_trial(folder))
            if record["on_trial"]:
                # Keep showing the author's limit, not the edited manifest.
                original = parse_manifest_bytes(
                    _read(folder / trial.ORIGINAL_MANIFEST), True) or {}
                record["blender_max"] = original.get(trial.MAXIMUM_KEY)
            results.append(record)
    return results


def scan_installed(addons_dir: Path | None, extensions_root: Path | None) -> list[dict]:
    """All installed plugins, legacy add-ons first, sorted by name.
    """
    plugins = scan_legacy_addons(addons_dir) + scan_extensions(extensions_root)
    return sorted(plugins, key=lambda plugin: plugin["name"].lower())
