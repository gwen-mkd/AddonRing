"""Find newer Blender releases on download.blender.org (read only).

Rules decided on 17/12:
- minor update = same series (5.2.0 -> 5.2.3), always offered, even when a
  newer series exists;
- major update = newer series (5.2 -> 5.3 or 6.0), installed next to the
  current one later, never replacing it.
This module only reads the public release listing; it downloads nothing.
The parsing functions are pure, so they are tested on saved HTML.
"""
import re
import urllib.error
import urllib.request

RELEASE_INDEX_URL = "https://download.blender.org/release/"
# Generic client name: no personal data goes out with the request.
USER_AGENT = "AddonRing/0.1 (Blender extension)"
TIMEOUT_SECONDS = 15
# We run Blender on Linux; other platforms' files are ignored.
PLATFORM_SUFFIX = "linux-x64"

_SERIES_PATTERN = re.compile(r'href="Blender(\d+)\.(\d+)/"')
_FILE_PATTERN = re.compile(r'href="blender-(\d+)\.(\d+)\.(\d+)-' + PLATFORM_SUFFIX)


class ReleaseCheckError(Exception):
    """Raised with a short, user-facing message when the listing cannot be read."""


def parse_series(index_html: str) -> list[tuple[int, int]]:
    """Release series listed on the index page, e.g. [(5, 1), (5, 2)]."""
    found = {(int(major), int(minor)) for major, minor in _SERIES_PATTERN.findall(index_html)}
    return sorted(found)


def parse_patch_versions(series_html: str, series: tuple[int, int]) -> list[tuple[int, int, int]]:
    """Linux releases of one series, e.g. [(5, 2, 0), (5, 2, 1)]."""
    found = {tuple(int(part) for part in match) for match in _FILE_PATTERN.findall(series_html)}
    return sorted(version for version in found if version[:2] == tuple(series))


def series_url(series: tuple[int, int]) -> str:
    return f"{RELEASE_INDEX_URL}Blender{series[0]}.{series[1]}/"


def newest_minor(current: tuple[int, int, int],
                 patches: list[tuple[int, int, int]]) -> tuple[int, int, int] | None:
    """Newest release of the current series above the current one, if any."""
    newer = [version for version in patches if version > tuple(current)]
    return max(newer) if newer else None


def newest_series(current: tuple[int, int, int],
                  series: list[tuple[int, int]]) -> tuple[int, int] | None:
    """Newest series above the current one, if any."""
    newer = [item for item in series if item > tuple(current[:2])]
    return max(newer) if newer else None


def fetch_text(url: str) -> str:
    """Download one listing page; any failure becomes a ReleaseCheckError."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ReleaseCheckError(f"Cannot read {url}: {error}") from error


def check_updates(current: tuple[int, int, int], fetch=fetch_text) -> dict:
    """Minor and major updates available for the running Blender.

    Returns {"minor": (5, 2, 3) or None, "major": (5, 3, 1) or None}.
    The major entry gives the newest release of the newest series, so the
    later "install next to it" step knows exactly what to fetch.
    fetch is injectable so tests never touch the real site.
    """
    current = tuple(current[:3])
    series = parse_series(fetch(RELEASE_INDEX_URL))
    patches = parse_patch_versions(fetch(series_url(current[:2])), current[:2])
    minor = newest_minor(current, patches)
    major = None
    major_series = newest_series(current, series)
    if major_series:
        major_patches = parse_patch_versions(fetch(series_url(major_series)), major_series)
        major = max(major_patches) if major_patches else (*major_series, 0)
    return {"minor": minor, "major": major}
