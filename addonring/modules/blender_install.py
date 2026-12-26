"""Major update: a new Blender next to the current one.

New folder blender-X.Y/, then a plain copy of portable/ (every plugin,
even old ones, and the preferences). The current install is only read:
it stays as it is, so no backup archive is needed.
Everything is prepared in a work folder and renamed at the end: a failure
or a Cancel never leaves a half-made blender-X.Y/.
Pure Python (no bpy): runs in a worker thread.
"""
import os
import shutil
from pathlib import Path

from . import launcher
from .blender_update import (BlenderUpdateError, check_staged, download_release, extract,
                             stop_if, version_text)
from .update_folders import (UpdateFolders, default_folders, launchers_problem,
                             versions_problem)

PORTABLE = "portable"
STAGED_NAME = "new"
# Archive and extracted version, without portable/ (its size is added).
FREE_BYTES_NEEDED = 3 * 1024 ** 3


def target_folder(folder: Path, version: tuple) -> Path:
    """The user's naming: blender-5.2/, then blender-5.3/ next to it."""
    return folder / f"blender-{version[0]}.{version[1]}"


def folder_size(folder: Path) -> int:
    return sum(path.lstat().st_size for path in folder.rglob("*"))


def install_problem(install: Path, version: tuple, folders: UpdateFolders) -> str:
    """Why the new version cannot be installed ("" when it can)."""
    if not (install / "blender-launcher").is_file():
        return "This Blender is not a Linux archive install"
    if not (install / PORTABLE).is_dir():
        return "This Blender has no portable folder to copy"
    problem = versions_problem(folders.versions, install) or launchers_problem(folders.launchers)
    if problem:
        return problem
    target = target_folder(folders.versions, version)
    if os.path.lexists(target):
        return f"{target} already exists"
    needed = FREE_BYTES_NEEDED + folder_size(install / PORTABLE)
    if shutil.disk_usage(folders.versions).free < needed:
        return f"Not enough free space in {folders.versions} ({needed / 1024 ** 3:.0f} GB needed)"
    return ""


def copy_portable(install: Path, staged: Path, cancelled) -> None:
    """Copy as is; links stay links (Dev Loader points to our dev/ folders)."""
    def copy(source, destination, **options):
        stop_if(cancelled)
        return shutil.copy2(source, destination, **options)
    try:
        shutil.copytree(install / PORTABLE, staged / PORTABLE, symlinks=True,
                        copy_function=copy)
    except (shutil.Error, OSError) as error:
        raise BlenderUpdateError(f"Cannot copy portable: {error}") from None


def install_next_to(install: Path, version: tuple, progress, cancelled,
                    folders: UpdateFolders | None = None, icon: Path | None = None,
                    **network) -> Path:
    """Download, extract, copy portable/, add the launcher; returns the new folder."""
    folders = folders or default_folders(install)
    problem = install_problem(install, version, folders)
    if problem:
        raise BlenderUpdateError(problem)
    target = target_folder(folders.versions, version)
    # On the same disk as the target: the last step is only a rename.
    work = folders.versions / f".{target.name}-install"
    work.mkdir(exist_ok=True)
    archive = download_release(version, work, progress, cancelled, **network)
    progress(f"Extracting Blender {version_text(version)}")
    staged = extract(archive, work / STAGED_NAME, cancelled)
    check_staged(staged, version)
    progress("Copying the portable folder (plugins and preferences)")
    copy_portable(install, staged, cancelled)
    stop_if(cancelled)
    # rename() would silently replace an empty folder made meanwhile.
    if os.path.lexists(target):
        raise BlenderUpdateError(f"{target} already exists")
    os.rename(staged, target)
    shutil.rmtree(work, ignore_errors=True)
    # Last, so a failure or a Cancel never leaves a launcher without Blender.
    try:
        launcher.write_launcher(folders.launchers, target, version, icon)
    except OSError as error:
        raise BlenderUpdateError(f"{target.name} is installed, but its launcher "
                                 f"could not be created: {error}") from None
    return target
