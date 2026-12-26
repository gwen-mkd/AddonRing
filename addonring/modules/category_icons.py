# Icons of the categories: Blender's own icons, stored by name in
# catalog.json, like Clean Panels does, so both can show the same ones.
import bpy

NONE = 'NONE'
_HIDDEN = {NONE, 'BLANK1'}
# Shown before anything is typed in the search field: one screen, not a thousand.
USUAL = (
    'MESH_CUBE', 'OUTLINER_OB_MESH', 'EDITMODE_HLT', 'MODIFIER', 'SCULPTMODE_HLT', 'UV',
    'MATERIAL', 'SHADING_RENDERED', 'TEXTURE', 'BRUSH_DATA', 'COLOR', 'NODETREE',
    'OUTLINER_OB_FORCE_FIELD', 'PHYSICS', 'PARTICLES', 'MOD_FLUIDSIM', 'MOD_CLOTH', 'FORCE_WIND',
    'BONE_DATA', 'ARMATURE_DATA', 'OUTLINER_OB_ARMATURE', 'POSE_HLT', 'ACTION', 'ANIM',
    'OUTLINER_OB_CURVES', 'STICKY_UVS_DISABLE', 'POINTCLOUD_DATA', 'OUTLINER_OB_CURVE',
    'GREASEPENCIL', 'WORLD', 'LIGHT', 'CAMERA_DATA', 'SCENE', 'RENDER_STILL', 'SEQUENCE',
    'SPEAKER', 'ASSET_MANAGER', 'FILE_FOLDER', 'IMPORT', 'EXPORT', 'WINDOW', 'PREFERENCES',
    'TOOL_SETTINGS', 'SNAP_ON', 'GIZMO', 'CURSOR', 'VIEW3D', 'SCRIPT', 'SOLO_ON', 'HEART',
    'FUND', 'GHOST_ENABLED', 'EXPERIMENTAL', 'LIGHT_SUN', 'OUTLINER_OB_VOLUME', 'MONKEY')
COLUMNS = 14
# The window must fit on a laptop screen: the rest is on the next pages.
PER_PAGE = COLUMNS * 12

_items: list[tuple] = []


def _all_names() -> list[str]:
    parameter = bpy.types.UILayout.bl_rna.functions['label'].parameters['icon']
    return [item.identifier for item in parameter.enum_items if item.identifier not in _HIDDEN]


def items() -> list[tuple]:
    """Enum items, built once: the icons of this Blender."""
    if not _items:
        _items.append((NONE, "None", "No icon", NONE, 0))
        _items.extend((name, name.replace("_", " ").capitalize(), "", name, number)
                      for number, name in enumerate(_all_names(), 1))
    return _items


def known(name: str) -> str:
    """The icon, or NONE when this Blender does not have it (names change
    between versions, and Clean Panels has some of its own)."""
    return name if any(name == item[0] for item in items()) else NONE


def shown(search: str, every: bool = False) -> list[str]:
    """Icons proposed for this search; when it is empty, the usual ones or all."""
    words = search.upper().split()
    if not words and not every:
        return [name for name in USUAL if known(name) != NONE]
    return [item[0] for item in items()[1:] if all(word in item[0] for word in words)]


def page_count(names: list[str]) -> int:
    return max(1, -(-len(names) // PER_PAGE))
