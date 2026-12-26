"""Menu launcher (.desktop) of a new Blender series, and its icon.

25/12: created next to the launchers made by hand, outside the
version folder, with exactly the same format. An existing file is never
overwritten, and adding it to the system menu stays manual.
Pure Python (no bpy).
"""
from pathlib import Path

# Icon shipped inside every Blender folder.
OFFICIAL_ICON = "blender.svg"
# Copied line for line from the user's own "Blender 5.2.desktop".
LAUNCHER = """[Desktop Entry]
Name=Blender {series}
GenericName=3D modeler
GenericName[fr]=Modeleur 3D
Comment=3D modeling, animation, rendering and post-production
Comment[fr]=Modélisation 3D, animation, rendu et post-production
Keywords=3d;cg;modeling;animation;painting;sculpting;texturing;video editing;video tracking;rendering;render engine;cycles;python;
Exec={program} %f
Icon={icon}
Terminal=true
Type=Application
PrefersNonDefaultGPU=true
Categories=Graphics;3DGraphics;
MimeType=application/x-blender;
StartupWMClass=Blender
Name[fr_FR]=Blender {series}
"""


def list_icons(folder: Path) -> list[Path]:
    return sorted(folder.glob("*.svg"))


def launcher_path(folder: Path, version: tuple) -> Path:
    return folder / f"Blender {version[0]}.{version[1]}.desktop"


def write_launcher(folder: Path, target: Path, version: tuple,
                   icon: Path | None = None) -> bool:
    """Create in folder the launcher of the Blender in target; False when
    one is already there (left as it is). Without an icon: the official one."""
    program = str(target / "blender-launcher")
    # Quotes only when needed, to keep the user's format.
    text = LAUNCHER.format(series=f"{version[0]}.{version[1]}",
                           program=f'"{program}"' if " " in program else program,
                           icon=icon or target / OFFICIAL_ICON)
    path = launcher_path(folder, version)
    try:
        file = path.open("x", encoding="utf-8")
    except FileExistsError:
        return False
    try:
        with file:
            file.write(text)
    except OSError:
        # Half-written by us: it would be kept as "already there".
        path.unlink(missing_ok=True)
        raise
    path.chmod(0o755)
    return True
