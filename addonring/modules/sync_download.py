"""Downloads from Superhive and the hub.json update that follows.

Safety rules (17/12, code rules § 6):
- 3 downloads at a time, each into its product folder;
- written to "<name>.part" first, size checked, SHA-256 computed, then
  renamed: a crash or a cut never leaves half a file under the real name;
- an existing file is never overwritten: same content -> kept as is,
  other content -> the new one gets "-<file_id>" in its name;
- a failed file only loses its own .part; the others go on;
- hub.json is backed up before being rewritten, and every sync leaves a
  journal in __CONFIG/.
Pure Python (no bpy): runs in a worker thread.
"""
import hashlib
import json
import os
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .hub_index import CONFIG_DIR_NAME, HUB_MANIFEST_NAME, config_file
from .superhive_api import SuperhiveError

PARALLEL_DOWNLOADS = 3
PART_SUFFIX = ".part"
# "15.8 MB" is rounded by Superhive: accept that much difference.
SIZE_TOLERANCE = 0.05
HASH_CHUNK = 1024 * 1024

STATUS_DONE = "downloaded"
STATUS_SAME = "already there"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(HASH_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def size_matches(actual: int, expected: int | None, size_text: str = "") -> bool:
    """Exact when Superhive gave bytes ("793 B"), else within the rounding."""
    if expected is None:
        return actual > 0
    if size_text.strip().upper().endswith(" B") or size_text.strip().isdigit():
        return actual == expected
    return abs(actual - expected) <= max(expected * SIZE_TOLERANCE, 1024)


def check_filename(filename: str) -> str:
    """Return the file name, or raise SuperhiveError when it is not a plain one.

    Why (audit 24/12): the name comes from Superhive, i.e. from the seller;
    "../x.zip", "/x.zip" or "a/b.zip" would write outside the product folder.
    """
    name = str(filename or "")
    if (not name.strip() or name in (".", "..") or "/" in name or "\\" in name
            or "\0" in name):
        raise SuperhiveError(f"unsafe file name refused: {name!r}")
    return name


def free_target(folder: Path, filename: str, file_id) -> Path:
    """Where a new file can go without overwriting anything."""
    target = folder / filename
    if not target.exists():
        return target
    stem, suffix = os.path.splitext(filename)
    return folder / f"{stem}-{file_id}{suffix}"


def download_one(client, job: dict, cancelled=lambda: False, on_bytes=None) -> dict:
    """job: order_item_id, file_id, filename, size, size_text, folder (Path).

    Returns the job with status, path, bytes, sha256 and error.
    """
    result = dict(job, status=STATUS_FAILED, path="", bytes=0, sha256="", error="")
    folder = Path(job["folder"])
    try:
        check_filename(job["filename"])
    except SuperhiveError as error:
        # Refused before anything is written: no .part, nothing to clean up.
        result["error"] = str(error)
        return result
    part = folder / (job["filename"] + f".{job['file_id']}" + PART_SUFFIX)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with open(part, "wb") as stream:
            written = client.download(job["order_item_id"], job["file_id"], stream,
                                      on_chunk=on_bytes, cancelled=cancelled)
        if not size_matches(written, job.get("size"), job.get("size_text", "")):
            raise SuperhiveError(f"size {written} bytes, expected {job.get('size_text')}")
        digest = sha256_of(part)
        same = folder / job["filename"]
        if same.is_file() and sha256_of(same) == digest:
            part.unlink()
            result.update(status=STATUS_SAME, path=str(same), bytes=written, sha256=digest)
            return result
        target = free_target(folder, job["filename"], job["file_id"])
        if target.exists():
            raise SuperhiveError(f"{target.name} already exists")
        os.replace(part, target)
        result.update(status=STATUS_DONE, path=str(target), bytes=written, sha256=digest)
    except (SuperhiveError, OSError) as error:
        result["error"] = str(error)
        if str(error) == "Cancelled":
            result["status"] = STATUS_CANCELLED
        # Only this file's own .part goes away; nothing else is touched.
        if part.exists():
            part.unlink()
    return result


def run_downloads(client, jobs: list[dict], cancelled=lambda: False,
                  on_result=None, on_bytes=None) -> list[dict]:
    """Download every job, PARALLEL_DOWNLOADS at a time."""
    def work(job):
        if cancelled():
            return dict(job, status=STATUS_CANCELLED, path="", bytes=0, sha256="",
                        error="Cancelled")
        result = download_one(client, job, cancelled, on_bytes)
        if on_result:
            on_result(result)
        return result
    with ThreadPoolExecutor(max_workers=PARALLEL_DOWNLOADS) as pool:
        return list(pool.map(work, jobs))


def _write_json(path: Path, data) -> None:
    """Atomic write, as catalog.json: never half a file."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=".json")
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
    umask = os.umask(0)
    os.umask(umask)
    os.chmod(temporary, 0o666 & ~umask)
    os.replace(temporary, path)


def update_hub_json(hub_dir: Path, results: list[dict], timestamp: str) -> Path | None:
    """Add the downloaded files to hub.json, after a backup; returns the backup folder.

    Entries are keyed by their path in the hub (file names can repeat
    across products); hub_index finds them by relative_path. Files
    downloaded outside the hub get "downloaded_to" instead.
    """
    done = [result for result in results if result["status"] in (STATUS_DONE, STATUS_SAME)]
    if not done:
        return None
    config_dir = hub_dir / CONFIG_DIR_NAME
    config_dir.mkdir(exist_ok=True)
    current = config_file(hub_dir, HUB_MANIFEST_NAME)
    backup = None
    data = {}
    if current.is_file():
        try:
            data = json.loads(current.read_text(encoding="utf-8"))
        except ValueError:
            data = None
        if not isinstance(data, dict):
            # As catalog.json: never written over, it holds the whole history.
            raise OSError(f"it cannot be read, restore it from {CONFIG_DIR_NAME}/backup-*")
        backup = config_dir / f"backup-{timestamp}"
        backup.mkdir(exist_ok=True)
        shutil.copy2(current, backup / HUB_MANIFEST_NAME)
    plugins = data.get("plugins") if isinstance(data.get("plugins"), dict) else {}
    for result in done:
        path = Path(result["path"])
        entry = {"file_id": result["file_id"], "order_item_id": result["order_item_id"],
                 "product_slug": result.get("product_slug", ""), "name": result.get("name", ""),
                 "filename": path.name, "size": result["bytes"], "sha256": result["sha256"],
                 "downloaded_at": timestamp, "version": None}
        # Blender version Superhive gives for the file's version: used when
        # the archive itself says nothing.
        for field, source in (("superhive_version", "version_title"),
                              ("superhive_blender_min", "blender_min")):
            if result.get(source):
                entry[field] = result[source]
        try:
            entry["relative_path"] = path.relative_to(hub_dir).as_posix()
            key = entry["relative_path"]
        except ValueError:
            # Annex file downloaded by hand outside the hub:
            # remembered as already downloaded.
            entry["downloaded_to"] = str(path)
            key = f"external:{result['file_id']}"
        plugins[key] = entry
    data.update(plugins=plugins, plugin_count=len(plugins), generated=timestamp,
                hub_dir=str(hub_dir))
    _write_json(config_dir / HUB_MANIFEST_NAME, data)
    return backup


def write_journal(hub_dir: Path, results: list[dict], timestamp: str) -> Path:
    """__CONFIG/sync-<timestamp>.json: what each file became."""
    config_dir = hub_dir / CONFIG_DIR_NAME
    config_dir.mkdir(exist_ok=True)
    journal = config_dir / f"sync-{timestamp}.json"
    fields = ("product_slug", "name", "order_item_id", "file_id", "filename", "size_text",
              "status", "path", "bytes", "sha256", "error", "kind")
    _write_json(journal, [{field: result.get(field, "") for field in fields}
                          for result in results])
    return journal
