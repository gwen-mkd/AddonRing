# Icon list shown next to the major update button: the SVG
# files of the icons folder (preferences), drawn in colour with Blender's previews.
import zlib
from pathlib import Path

import bpy
import bpy.utils.previews

from . import launcher
from .preferences import get_update_folders, running_install

OFFICIAL = "OFFICIAL"

_previews = None
# Blender requires the items of a dynamic enum to stay referenced.
_items: list[tuple] = []


def _icon_id(path: Path) -> int:
    key = str(path)
    if key not in _previews:
        _previews.load(key, key, 'IMAGE')
    return _previews[key].icon_id


def _number(value: str) -> int:
    """Blender remembers this number, not the path: it must not depend on the
    position, or adding a file would silently select its neighbour."""
    return 0 if value == OFFICIAL else zlib.crc32(value.encode()) & 0x7FFFFFFF


def enum_items(self, context):
    choices = [(OFFICIAL, "Official", "Icon shipped with Blender",
                running_install() / launcher.OFFICIAL_ICON)]
    choices.extend((str(path), path.stem, str(path)) + (path,)
                   for path in launcher.list_icons(get_update_folders(context).icons))
    _items[:] = [(value, label, tip, _icon_id(path), _number(value))
                 for value, label, tip, path in choices]
    return _items


def chosen_icon(state) -> Path | None:
    """The selected file, None for the official icon of the new Blender."""
    value = state.launcher_icon
    return Path(value) if value and value != OFFICIAL else None


def register():
    global _previews
    _previews = bpy.utils.previews.new()


def unregister():
    global _previews
    bpy.utils.previews.remove(_previews)
    _previews = None
