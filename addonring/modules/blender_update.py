"""Minor update of the running Blender, in place.

Everything slow or fallible happens while Blender stays open, in a work
folder next to the install: download, size and SHA-256, extraction, trial
run, backup archive. The files are only swapped by blender_update_helper
once Blender is closed. portable/ (plugins, preferences) never moves.

The backup is one archive in <parent>/old/, that the user deletes by hand
when the new version works (or extracts by hand to go back: no button).
Pure Python (no bpy): runs in a worker thread.
"""
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import blender_release
from .blender_update_helper import (KEPT_NAMES, OLD_NAME, RESULT_NAME, blender_version,
                                    clean_environment)
from .update_folders import backups_problem, default_folders

HELPER_PATH = Path(__file__).resolve().parent / "blender_update_helper.py"
PLAN_NAME = "plan.json"
# Apart from the plan, that the helper may be reading at the same moment.
PID_NAME = "helper.pid"
STAGED_NAME = "new"
# Preferences copied in the backup, apart from the program files.
PREFERENCES_MEMBER = "_preferences"
PREFERENCES_FILE = "userpref.blend"
# Archive, extracted version and backup together, with some margin.
FREE_BYTES_NEEDED = 5 * 1024 ** 3
CHUNK = 1024 * 1024
TIMEOUT_SECONDS = 60
MAX_TRIES = 3
BACKOFF_SECONDS = 2
# Fast on purpose: the archive is temporary.
GZIP_LEVEL = 1
CANCELLED = "Cancelled"
RESULT_SHOWN_SECONDS = 24 * 3600


class BlenderUpdateError(Exception):
    """Raised with a short, user-facing message; the install is untouched."""


def version_text(version: tuple) -> str:
    return ".".join(str(part) for part in version)


def work_folder(install: Path) -> Path:
    """Next to the install, so the swap is only renames on one disk."""
    return install.parent / f".{install.name}-update"


def install_problem(install: Path, series: tuple[int, int]) -> str:
    """Why this Blender cannot be replaced in place ("" when it can)."""
    if not (install / "blender-launcher").is_file() or \
            not (install / f"{series[0]}.{series[1]}").is_dir():
        return "This Blender is not a Linux archive install"
    if not (install / "portable").is_dir():
        return "This Blender has no portable folder"
    if not os.access(install, os.W_OK) or not os.access(install.parent, os.W_OK):
        return f"Cannot write in {install.parent}"
    if not shutil.which("python3"):
        return "python3 is needed on this system to replace Blender once closed"
    if shutil.disk_usage(install.parent).free < FREE_BYTES_NEEDED:
        return f"Not enough free space in {install.parent} (5 GB needed)"
    return ""


def stop_if(cancelled) -> None:
    if cancelled():
        raise BlenderUpdateError(CANCELLED)


def expected_sha256(listing: str, filename: str) -> str:
    """The digest of one file in blender.org's blender-X.Y.Z.sha256."""
    for line in listing.splitlines():
        digest, _, name = line.strip().partition(" ")
        if name.strip().lstrip("*") == filename and re.fullmatch(r"[0-9a-f]{64}", digest):
            return digest
    raise BlenderUpdateError(f"No checksum published for {filename}")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        while chunk := stream.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _fetch_file(url: str, target: Path, progress, cancelled, urlopen) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": blender_release.USER_AGENT})
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response, open(target, "wb") as stream:
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        while chunk := response.read(CHUNK):
            stop_if(cancelled)
            stream.write(chunk)
            done += len(chunk)
            percent = f" {100 * done // total}%" if total else ""
            progress(f"Downloading{percent} ({done // CHUNK} MB)")
    if total and done != total:
        raise OSError(f"{done} bytes received, {total} expected")


def download_release(version: tuple, work: Path, progress, cancelled,
                     fetch_text=blender_release.fetch_text,
                     urlopen=urllib.request.urlopen, sleep=time.sleep) -> Path:
    """The verified Linux archive of this version, reused when already there."""
    text = version_text(version)
    base = blender_release.series_url(version[:2])
    filename = f"blender-{text}-{blender_release.PLATFORM_SUFFIX}.tar.xz"
    try:
        digest = expected_sha256(fetch_text(f"{base}blender-{text}.sha256"), filename)
    except blender_release.ReleaseCheckError as error:
        raise BlenderUpdateError(str(error)) from None
    archive, part = work / filename, work / (filename + ".part")
    if archive.is_file() and _sha256(archive) == digest:
        return archive
    problem = ""
    for attempt in range(1, MAX_TRIES + 1):
        try:
            _fetch_file(base + filename, part, progress, cancelled, urlopen)
        except (urllib.error.URLError, OSError) as error:
            problem = str(error)
            sleep(BACKOFF_SECONDS ** attempt)
            continue
        progress("Checking the download")
        if _sha256(part) == digest:
            os.replace(part, archive)
            return archive
        problem = "wrong SHA-256"
    raise BlenderUpdateError(f"Download failed: {problem}")


def _members(archive: tarfile.TarFile, cancelled):
    for member in archive:
        stop_if(cancelled)
        yield member


def extract(archive_path: Path, staged: Path, cancelled) -> Path:
    """Extract into an empty folder; returns the folder that holds `blender`.

    blender.org archives have one top folder.
    """
    if staged.exists():
        shutil.rmtree(staged)
    staged.mkdir()
    try:
        with tarfile.open(archive_path) as archive:
            archive.extractall(staged, members=_members(archive, cancelled),
                               filter="data")
    except (tarfile.TarError, OSError, EOFError) as error:
        raise BlenderUpdateError(f"Cannot extract {archive_path.name}: {error}") from None
    folders = list(staged.iterdir())
    if len(folders) == 1 and folders[0].is_dir():
        # Bring the files up, so the staged folder has a fixed name.
        top = folders[0].rename(staged.with_name(STAGED_NAME + "-top"))
        staged.rmdir()
        top.rename(staged)
    return staged


def check_staged(staged: Path, version: tuple) -> None:
    """The extracted Blender must run on this machine before we go further."""
    found = blender_version(staged)
    if found != version_text(version):
        raise BlenderUpdateError(f"The extracted Blender does not run (found: {found or 'none'})")


def create_backup(install: Path, folder: Path, version: tuple, config_dir: Path, cancelled,
                  timestamp: str) -> Path:
    """Archive the program (without portable/) and userpref.blend, then re-read it."""
    try:
        folder.mkdir(exist_ok=True)
    except OSError as error:
        raise BlenderUpdateError(f"Backup failed: {error}") from None
    target = folder / f"blender-{version_text(version)}-backup-{timestamp}.tar.gz"
    part = target.with_name(target.name + ".part")

    def keep_going(member):
        stop_if(cancelled)
        return member

    try:
        # The preferences hold the Superhive key: for this user only.
        part.unlink(missing_ok=True)
        part.touch(mode=0o600)
        with tarfile.open(part, "w:gz", compresslevel=GZIP_LEVEL) as archive:
            for entry in sorted(install.iterdir()):
                if entry.name not in KEPT_NAMES:
                    archive.add(entry, arcname=entry.name, filter=keep_going)
            preferences = config_dir / PREFERENCES_FILE
            if preferences.is_file():
                archive.add(preferences, arcname=f"{PREFERENCES_MEMBER}/{PREFERENCES_FILE}")
            written = len(archive.getmembers())
        # Reading everything back checks gzip's own CRC.
        with tarfile.open(part) as archive:
            readable = 0
            for _member in archive:
                stop_if(cancelled)
                readable += 1
        if readable != written:
            raise BlenderUpdateError("The backup archive is incomplete")
        os.replace(part, target)
    except (tarfile.TarError, OSError, EOFError) as error:
        raise BlenderUpdateError(f"Backup failed: {error}") from None
    finally:
        part.unlink(missing_ok=True)
    return target


def start_helper(install: Path, version: tuple, relaunch: bool = True) -> int:
    """Write the plan and start the detached helper; returns its process id."""
    work = work_folder(install)
    (work / RESULT_NAME).unlink(missing_ok=True)
    plan_path = work / PLAN_NAME
    plan = {"install": str(install), "staged": str(work / STAGED_NAME), "work": str(work),
            "version": version_text(version), "relaunch": relaunch}
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    # A new session: closing the console of Blender must not stop it.
    with open(work / "helper.log", "w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [shutil.which("python3"), "-I", str(HELPER_PATH), str(plan_path)],
            stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
            cwd=str(work), env=clean_environment())
    (work / PID_NAME).write_text(str(process.pid), encoding="utf-8")
    return process.pid


def _prepare_work(install: Path) -> Path:
    work = work_folder(install)
    if waiting_version(install):
        raise BlenderUpdateError("An update is already waiting for Blender to close")
    if (work / OLD_NAME).exists():
        # Left by a power cut during the swap: never delete it blindly.
        raise BlenderUpdateError(f"An earlier update was interrupted, look in {work}")
    work.mkdir(exist_ok=True)
    return work


def prepare_update(install: Path, current: tuple, version: tuple, config_dir: Path,
                   progress, cancelled, relaunch: bool = True,
                   backups: Path | None = None, **network) -> Path:
    """Everything up to the waiting helper; returns the backup archive."""
    backups = backups or default_folders(install).backups
    problem = backups_problem(backups, install)
    if problem:
        raise BlenderUpdateError(problem)
    work = _prepare_work(install)
    archive = download_release(version, work, progress, cancelled, **network)
    progress(f"Extracting Blender {version_text(version)}")
    check_staged(extract(archive, work / STAGED_NAME, cancelled), version)
    progress(f"Saving Blender {version_text(current)} in an archive")
    backup = create_backup(install, backups, current, config_dir, cancelled,
                           time.strftime("%Y%m%d-%H%M%S"))
    archive.unlink()
    stop_if(cancelled)
    start_helper(install, version, relaunch)
    return backup


def _helper_pid(install: Path) -> int:
    """Process id of our running helper, 0 when there is none."""
    try:
        pid = int((work_folder(install) / PID_NAME).read_text(encoding="utf-8"))
        command = Path(f"/proc/{pid}/cmdline").read_bytes()
    except (OSError, ValueError):
        return 0
    # The pid may belong to another program after a restart of the machine.
    return pid if HELPER_PATH.name.encode() in command else 0


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def waiting_version(install: Path) -> str:
    """Version that will be installed when Blender closes, "" when none."""
    plan = _read_json(work_folder(install) / PLAN_NAME)
    return str(plan.get("version", "")) if _helper_pid(install) else ""


def cancel_waiting(install: Path) -> None:
    """Stop our own waiting helper: nothing was changed yet."""
    pid = _helper_pid(install)
    if pid:
        os.kill(pid, signal.SIGTERM)
    (work_folder(install) / PLAN_NAME).unlink(missing_ok=True)


def last_result(install: Path) -> dict:
    """{"ok", "message"} of a recent swap, {} when there is none."""
    path = work_folder(install) / RESULT_NAME
    # Old news would stay in the panel for ever.
    if not path.is_file() or time.time() - path.stat().st_mtime > RESULT_SHOWN_SECONDS:
        return {}
    return _read_json(path)
