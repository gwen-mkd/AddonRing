"""Where Blender updates put things: new versions, launchers, icons, backups.

25/12: the four folders are shown in the preferences and can be
changed. Changing one never moves an existing file.
Pure Python (no bpy).
"""
import os
from dataclasses import dataclass
from pathlib import Path

ICONS_FOLDER = "icons"
BACKUP_FOLDER = "old"


@dataclass(frozen=True)
class UpdateFolders:
    versions: Path
    launchers: Path
    icons: Path
    backups: Path


def default_folders(install: Path) -> UpdateFolders:
    """The user's layout: everything next to the folder of the running Blender."""
    root = install.parent
    return UpdateFolders(root, root, root / ICONS_FOLDER, root / BACKUP_FOLDER)


def downloads_folder(home: Path, config: Path) -> Path:
    """The user's own downloads folder: Linux names it in the language of the
    session, and writes that name in user-dirs.dirs."""
    try:
        lines = (config / "user-dirs.dirs").read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        lines = []
    for line in lines:
        name, _, value = line.strip().partition("=")
        value = value.strip().strip('"')
        if name == "XDG_DOWNLOAD_DIR" and value.startswith(("$HOME/", "/")):
            return Path(value.replace("$HOME", str(home), 1))
    return home / "Downloads"


def _write_problem(folder: Path) -> str:
    if not folder.is_absolute() or not folder.is_dir():
        return f"Folder not found: {folder}"
    if not os.access(folder, os.W_OK):
        return f"Cannot write in {folder}"
    return ""


def _inside(folder: Path, install: Path) -> bool:
    return folder.resolve().is_relative_to(install.resolve())


def versions_problem(folder: Path, install: Path) -> str:
    if _inside(folder, install):
        return f"{folder} is inside this Blender: choose another folder"
    return _write_problem(folder)


def launchers_problem(folder: Path) -> str:
    return _write_problem(folder)


def icons_problem(folder: Path) -> str:
    return "" if folder.is_absolute() and folder.is_dir() else f"Folder not found: {folder}"


def backups_problem(folder: Path, install: Path) -> str:
    # Inside the install, the archive would hold itself and be replaced too.
    if _inside(folder, install):
        return f"{folder} is inside this Blender: choose another folder"
    # A missing folder is made by the first backup, but not a whole path.
    return _write_problem(folder if folder.exists() else folder.parent)
