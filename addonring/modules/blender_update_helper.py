"""Swap the program files of a Blender install once Blender is closed.

Started by blender_update as a separate process, with the system Python:
a running Blender cannot replace its own files, and the helper must not
use the Python that it is about to move.

Standard library only and no import from the extension: it is run as
    python3 -I blender_update_helper.py <plan.json>
Plan: install, staged, work (folders), version ("5.2.6"), relaunch (bool).

Safety: portable/ is never touched; every step is a rename
on the same disk, undone in reverse order when anything fails, and the
new Blender must answer --version before the old files go away.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

# Preferences, plugins and settings of a portable Blender.
KEPT_NAMES = {"portable"}
RESULT_NAME = "result.json"
OLD_NAME = "replaced"
POLL_SECONDS = 1.0
VERSION_TIMEOUT = 60
_VERSION_PATTERN = re.compile(r"^Blender (\d+\.\d+\.\d+)", re.MULTILINE)


def clean_environment() -> dict:
    """The environment without the libraries blender-launcher puts first."""
    hidden = ("LD_LIBRARY_PATH", "LD_PRELOAD", "BLENDER_RESTORE_LD_PRELOAD")
    return {name: value for name, value in os.environ.items() if name not in hidden}


def blender_version(install: Path) -> str:
    """Version printed by <install>/blender, "" when it does not run."""
    try:
        done = subprocess.run([str(install / "blender"), "--version"], capture_output=True,
                              text=True, timeout=VERSION_TIMEOUT, env=clean_environment())
    except (OSError, subprocess.TimeoutExpired):
        return ""
    match = _VERSION_PATTERN.search(done.stdout)
    return match.group(1) if match and done.returncode == 0 else ""


def running_from(install: Path) -> list[int]:
    """Processes whose program file is inside the install (every open Blender)."""
    root = str(install.resolve()) + os.sep
    found = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            program = os.readlink(entry / "exe")
        except OSError:
            continue  # gone meanwhile, or another user's process
        if program.startswith(root):
            found.append(int(entry.name))
    return found


def undo(moves: list[tuple[Path, Path]]) -> None:
    for source, target in reversed(moves):
        os.rename(target, source)


def swap(install: Path, staged: Path, old: Path) -> list[tuple[Path, Path]]:
    """Move the old entries to `old` and the staged ones in; returns the moves.

    Entries the new version does not have (the user's own files, portable/)
    stay where they are, as when extracting over the folder by hand.
    """
    old.mkdir()
    moves = []
    try:
        for new in sorted(staged.iterdir()):
            if new.name in KEPT_NAMES:
                continue
            current = install / new.name
            if os.path.lexists(current):
                os.rename(current, old / new.name)
                moves.append((current, old / new.name))
            os.rename(new, current)
            moves.append((new, current))
    except OSError:
        undo(moves)
        raise
    return moves


def apply(plan: dict) -> dict:
    """Swap, check the result, roll back when the new Blender does not run."""
    install, staged = Path(plan["install"]), Path(plan["staged"])
    old = Path(plan["work"]) / OLD_NAME
    try:
        moves = swap(install, staged, old)
    except OSError as error:
        old.rmdir()
        return {"ok": False, "message": f"Update failed, nothing changed: {error}"}
    found = blender_version(install)
    if found != plan["version"]:
        undo(moves)
        old.rmdir()
        return {"ok": False, "message": f"Blender {plan['version']} did not start, "
                                        "the previous version was put back"}
    return {"ok": True, "message": f"Blender {plan['version']} installed"}


def desktop_file(install: Path, folder: Path | None = None) -> Path | None:
    """The user's own menu shortcut for this install, if any."""
    folder = folder or Path.home() / ".local/share/applications"
    for path in sorted(folder.glob("*.desktop")):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for line in text.splitlines():
            if line.startswith("Exec=") and f"{install}{os.sep}" in line:
                return path
    return None


def relaunch(install: Path) -> None:
    """Reopen Blender through the user's shortcut (it opens the console too)."""
    options = {"env": clean_environment(), "start_new_session": True,
               "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL,
               "stderr": subprocess.DEVNULL, "cwd": str(Path.home())}
    shortcut = desktop_file(install)
    if shortcut and shutil.which("gio"):
        if subprocess.run(["gio", "launch", str(shortcut)], **options).returncode == 0:
            return
    subprocess.Popen([str(install / "blender-launcher")], **options)


def main(plan_path: str) -> int:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    install, work = Path(plan["install"]), Path(plan["work"])
    # Cancel sends SIGTERM: fine while waiting, ignored once files move.
    while running_from(install):
        time.sleep(POLL_SECONDS)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    result = apply(plan)
    (work / RESULT_NAME).write_text(json.dumps(result), encoding="utf-8")
    Path(plan_path).unlink()
    if result["ok"]:
        # Only our own work folder: the old program is in the backup archive.
        for name in (OLD_NAME, Path(plan["staged"]).name):
            shutil.rmtree(work / name, ignore_errors=True)
    if plan.get("relaunch", True):
        relaunch(install)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
