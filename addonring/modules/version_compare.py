"""Version parsing, Blender compatibility and plugin state.

Pure Python (no bpy) so it can be unit-tested outside Blender.
"""
import re

# Plugin states shown in the panel. Kept as constants because the panel
# picks an icon for each one.
STATE_UP_TO_DATE = "Up to date"
STATE_UPDATE_IN_HUB = "Update in hub"
STATE_NOT_IN_HUB = "Not in hub"
# Installed from extensions.blender.org: Blender updates it, not the hub
#.
STATE_BLENDER_EXTENSIONS = "Blender Extensions"
STATE_NO_COMPATIBLE = "No compatible version in hub"
STATE_INCOMPATIBLE = "Incompatible with this Blender"
STATE_UNKNOWN = "Unknown version"
# Running past its author's maximum Blender version ("Try anyway", 25/12).
STATE_ON_TRIAL = "On trial"
# Left beside the newer kind of the same plugin (audit 26/12): nothing to update.
STATE_OLD_COPY = "Old copy"
# "Ignored" replaced "Archived" on 17/12 (the user): same meaning, one word for
# the whole hub (list, sync, old blacklist).
STATE_IGNORED = "Ignored"

UNKNOWN = "?"

_NUMBER_PATTERN = re.compile(r"\d+")


def parse_version(value) -> tuple[int, ...] | None:
    """Turn "1.2.3", "v1.2", (1, 2, 3) or "5.2.0-beta" into a comparable tuple.

    Returns None when no number can be read, so callers can tell
    "unknown" apart from "0.0.0".
    """
    if value is None:
        return None
    if isinstance(value, (tuple, list)):
        numbers = [int(part) for part in value if isinstance(part, int)]
        return tuple(numbers) or None
    numbers = [int(part) for part in _NUMBER_PATTERN.findall(str(value))[:3]]
    return tuple(numbers) or None


def _padded(version: tuple[int, ...]) -> tuple[int, ...]:
    # (5, 2) and (5, 2, 0) must compare as equal.
    return tuple(version) + (0,) * (3 - len(version))


def compare_versions(left, right) -> int | None:
    """Return -1, 0 or 1, or None when one side cannot be read."""
    left_tuple, right_tuple = parse_version(left), parse_version(right)
    if left_tuple is None or right_tuple is None:
        return None
    left_tuple, right_tuple = _padded(left_tuple), _padded(right_tuple)
    return (left_tuple > right_tuple) - (left_tuple < right_tuple)


def format_version(value) -> str:
    """Display form of a version: "1.2.3", or "?" when unknown."""
    if value is None or value == "":
        return UNKNOWN
    if isinstance(value, (tuple, list)):
        return ".".join(str(part) for part in value)
    return str(value)


def format_blender_range(minimum, maximum) -> str:
    """Display form of a Blender range, e.g. ">= 4.2" or "4.2 - 5.1"."""
    minimum_text = format_version(minimum)
    if maximum:
        return f"{minimum_text} - {format_version(maximum)}"
    if minimum_text == UNKNOWN:
        return UNKNOWN
    return f">= {minimum_text}"


def short_blender_range(text: str) -> str:
    """">= 4.2.0" as "≥ v4.2.0", "4.2.0 - 5.1.0" as "v4.2.0 - v5.1.0"."""
    if text == UNKNOWN:
        return "v?"
    if text.startswith(">= "):
        return f"≥ v{text[3:]}"
    return " - ".join(f"v{part}" for part in text.split(" - "))


def is_compatible(blender_version, minimum, maximum) -> bool | None:
    """True when blender_version fits [minimum, maximum).

    The maximum is exclusive, as in Blender's extension manifest.
    Returns None when the minimum is unknown: we cannot decide, and the
    panel must say so instead of guessing.
    """
    if parse_version(minimum) is None:
        return None
    if compare_versions(blender_version, minimum) < 0:
        return False
    if maximum and parse_version(maximum) is not None:
        return compare_versions(blender_version, maximum) < 0
    return True


def fits_platform(entry: dict, platform: str | None) -> bool:
    """An archive naming no platform works everywhere (pure Python add-ons)."""
    platforms = entry.get("platforms") or []
    return platform is None or not platforms or platform in platforms


def pick_best_hub_entry(entries: list[dict], blender_version,
                        platform: str | None = None) -> dict | None:
    """Highest hub version that is not known to be incompatible.

    An entry with an unknown range is still offered: old add-ons often
    have no reliable range, and the user decides by hand. Archives built for
    another platform are never offered (decided 17/12: the hub keeps
    every platform, the extension picks the right one).
    """
    candidates = [
        entry for entry in entries
        if is_compatible(blender_version, entry.get("blender_min"),
                         entry.get("blender_max")) is not False
        and fits_platform(entry, platform)
        and parse_version(entry.get("version")) is not None
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda entry: _padded(parse_version(entry["version"])))


def compute_state(installed: dict, hub_entries: list[dict], blender_version,
                  best_entry: dict | None) -> str:
    """State of one installed plugin, compared with the hub."""
    own_fit = is_compatible(blender_version, installed.get("blender_min"),
                            installed.get("blender_max"))
    if own_fit is False:
        return STATE_INCOMPATIBLE
    if not hub_entries:
        return STATE_NOT_IN_HUB
    if best_entry is None:
        return STATE_NO_COMPATIBLE
    order = compare_versions(installed.get("version"), best_entry.get("version"))
    if order is None:
        return STATE_UNKNOWN
    return STATE_UPDATE_IN_HUB if order < 0 else STATE_UP_TO_DATE
