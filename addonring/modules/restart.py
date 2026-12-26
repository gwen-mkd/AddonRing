"""When an install or uninstall needs a Blender restart (audit of 17/12).

Read in Blender 5.2's own scripts (bl_pkg/bl_extension_ops.py,
bl_operators/userpref.py, modules/addon_utils.py):
- an extension update is handled by Blender (disable, unload, install,
  enable again): no restart, unless one of the cases below;
- Python cannot unload compiled code (.so/.pyd/.dll) nor wheels already
  imported: the old ones stay in memory;
- files Blender could not delete are staged as "stale" and only removed
  at the next start (it then writes <config>/stale-pending);
- a plugin that does not come back enabled after the update is in an
  unknown state;
- a legacy add-on that was loaded is replaced on disk, but its old code
  is only gone from memory after a restart, to be safe.
Pure Python (no bpy).
"""
import sys
from pathlib import Path

# Written by Blender (addon_utils._stale_pending_filepath) when some files
# could not be removed and will be at the next start.
STALE_PENDING_NAME = "stale-pending"
COMPILED_MODULE_SUFFIXES = (".so", ".pyd", ".dll", ".dylib")
# The folder where Blender unpacks the wheels of every extension.
WHEELS_FOLDER = ".local"

REASON_COMPILED = "compiled code or wheels were loaded"
REASON_STALE = "Blender will remove leftover files at the next start"
REASON_NOT_ENABLED = "the plugin did not come back enabled"
REASON_LEGACY = "the old code of a legacy add-on stays in memory"


def compiled_modules(modules: dict, module_name: str, wheels_dir: str = "") -> list[str]:
    """Loaded modules of this plugin (or of the extension wheels) that are compiled.

    modules is sys.modules (name -> module); kept as a parameter for tests.
    """
    prefix = module_name + "."
    found = []
    for name, module in list(modules.items()):
        path = str(getattr(module, "__file__", "") or "")
        if not path.endswith(COMPILED_MODULE_SUFFIXES):
            continue
        ours = name == module_name or name.startswith(prefix)
        in_wheels = bool(wheels_dir) and path.startswith(wheels_dir)
        if ours or in_wheels:
            found.append(name)
    return found


def purge_modules(module_name: str) -> None:
    """Forget the modules of a disabled plugin, so the next import reads the
    files: disabling only calls unregister(), Python keeps the old code."""
    for name in list(sys.modules):
        if name == module_name or name.startswith(module_name + "."):
            del sys.modules[name]


def stale_pending(config_dir: str) -> bool:
    return bool(config_dir) and (Path(config_dir) / STALE_PENDING_NAME).is_file()


def restart_reasons(*, compiled_loaded: bool, stale_before: bool, stale_after: bool,
                    expected_enabled: bool, enabled_after: bool,
                    legacy_loaded_replaced: bool) -> list[str]:
    """Why a restart is recommended after an operation; empty = not needed."""
    reasons = []
    if compiled_loaded:
        reasons.append(REASON_COMPILED)
    if stale_after and not stale_before:
        reasons.append(REASON_STALE)
    if expected_enabled and not enabled_after:
        reasons.append(REASON_NOT_ENABLED)
    if legacy_loaded_replaced:
        reasons.append(REASON_LEGACY)
    return reasons


def message(changes: dict[str, tuple[str, list[str]]]) -> str:
    """One friendly sentence. changes: {plugin: ("updated", reasons)}."""
    names = list(changes)
    if len(names) == 1:
        verb, reasons = changes[names[0]]
        if REASON_NOT_ENABLED in reasons:
            return f"{names[0]} did not start again: restart Blender."
        return f"{names[0]} was {verb}: restart Blender to finish."
    if len(names) == 2:
        return f"{names[0]} and {names[1]} have changed: restart Blender to finish."
    return f"{len(names)} plugins have changed: restart Blender to finish."


def details(changes: dict[str, tuple[str, list[str]]]) -> str:
    """The technical reasons, one plugin per line, for the tooltip."""
    return "\n".join(f"{name}: {', '.join(reasons)}" for name, (_verb, reasons)
                     in changes.items())
