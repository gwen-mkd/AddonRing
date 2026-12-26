"""Try a plugin past the maximum Blender version its author declared.

Blender refuses to load an extension whose manifest has a
blender_version_max it has reached. A trial removes that single line from
the INSTALLED copy of the plugin, and keeps the original manifest next to
it. Blender itself and the hub archives are never modified.

The kept file is the only record of a trial: updating or uninstalling the
plugin replaces its folder, which ends the trial with nothing to clean up.

Pure Python (no bpy) so it can be unit-tested outside Blender.
"""
import os
import re
import shutil
import tomllib
from pathlib import Path

from .version_compare import compare_versions, fits_platform

MANIFEST = "blender_manifest.toml"
ORIGINAL_MANIFEST = "blender_manifest.toml.hub-original"
MAXIMUM_KEY = "blender_version_max"
_TEMPORARY_SUFFIX = ".hub-tmp"
_MAXIMUM_LINE = re.compile(rf"^[ \t]*{MAXIMUM_KEY}[ \t]*=.*(?:\r?\n|\Z)", re.MULTILINE)


class TrialError(Exception):
    """A trial that cannot start or end; the message is shown to the user."""


def is_on_trial(folder: Path) -> bool:
    return (Path(folder) / ORIGINAL_MANIFEST).is_file()


def is_supported(folder: Path) -> bool:
    """A dev link is left alone: its folder is shared by every Blender
    version, so editing it would not stay a local change."""
    folder = Path(folder)
    return not folder.is_symlink() and (folder / MANIFEST).is_file()


def can_try(installed: dict, blender_version, platform: str | None) -> bool:
    """True only when the author's maximum is what stops the plugin.

    A wrong platform or a too old Blender are real incompatibilities, not
    a precaution of the author: no trial for them.
    """
    if installed.get("on_trial") or not installed.get("trial_supported"):
        return False
    above_minimum = compare_versions(blender_version, installed.get("blender_min"))
    against_maximum = compare_versions(blender_version, installed.get("blender_max"))
    if above_minimum is None or against_maximum is None:
        return False
    return above_minimum >= 0 and against_maximum >= 0 and fits_platform(installed, platform)


def _parse(data: bytes, name: str) -> tuple[str, dict]:
    try:
        text = data.decode("utf-8")
        return text, tomllib.loads(text)
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise TrialError(f"Cannot read {name}: {error}") from None


def without_maximum(data: bytes) -> bytes:
    """The manifest without its maximum version, everything else identical."""
    text, before = _parse(data, MANIFEST)
    if MAXIMUM_KEY not in before:
        raise TrialError("This plugin has no maximum Blender version")
    edited = _MAXIMUM_LINE.sub("", text).encode("utf-8")
    # Compared as data, so an unusual layout is refused instead of damaged.
    _text, after = _parse(edited, MANIFEST)
    del before[MAXIMUM_KEY]
    if after != before:
        raise TrialError(f"Unusual {MANIFEST}: not modified")
    return edited


def start_trial(folder: Path) -> None:
    """Keep the original manifest, then remove the maximum version."""
    folder = Path(folder)
    if not is_supported(folder):
        raise TrialError(f"No editable {MANIFEST} in {folder}")
    if is_on_trial(folder):
        raise TrialError("Already on trial")
    manifest, original = folder / MANIFEST, folder / ORIGINAL_MANIFEST
    temporary = folder / (MANIFEST + _TEMPORARY_SUFFIX)
    try:
        edited = without_maximum(manifest.read_bytes())
        temporary.write_bytes(edited)
        shutil.copymode(manifest, temporary)
        shutil.copy2(manifest, original)
        # Renamed in one step: Blender never sees a half-written manifest.
        os.replace(temporary, manifest)
    except OSError as error:
        temporary.unlink(missing_ok=True)
        original.unlink(missing_ok=True)
        raise TrialError(f"Cannot edit {manifest}: {error}") from None


def restore(folder: Path) -> None:
    """Put the author's manifest back; the trial is over."""
    folder = Path(folder)
    original = folder / ORIGINAL_MANIFEST
    if not is_on_trial(folder):
        raise TrialError("Not on trial")
    try:
        _parse(original.read_bytes(), ORIGINAL_MANIFEST)
        os.replace(original, folder / MANIFEST)
    except OSError as error:
        raise TrialError(f"Cannot restore {folder / MANIFEST}: {error}") from None
