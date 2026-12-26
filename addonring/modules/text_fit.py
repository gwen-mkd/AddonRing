# Will this text be cut? Blender shortens a label that is too long without a
# word, so the panel measures it first and gives it more room.
import blf

FONT = 0
# Icon, margins and rounding, in unscaled pixels.
MARGIN = 34


def _scale(context) -> float:
    return context.preferences.system.ui_scale


def width(context, text: str, margin: float = MARGIN) -> float:
    """Pixels taken by a label with its icon, or with another margin."""
    points = context.preferences.ui_styles[0].widget.points
    blf.size(FONT, points * _scale(context))
    return blf.dimensions(FONT, text)[0] + margin * _scale(context)


def available(context) -> float:
    """Pixels of a full line of the panel (the tabs are on its right)."""
    return context.region.width - 40 * _scale(context)


def fits(context, *texts: str) -> bool:
    """These texts can be side by side on one line."""
    return sum(width(context, text) for text in texts) <= available(context)


def lines(context, text: str, *beside: str) -> list[str]:
    """The text cut into lines that can be read in full, with these texts beside it."""
    found = [""]
    for word in text.split():
        longer = f"{found[-1]} {word}".strip()
        if found[-1] and not fits(context, longer, *beside):
            found.append(word)
        else:
            found[-1] = longer
    return found


def side_by_side(layout, context, *texts: str) -> list:
    """One cell per text on one line, each as wide as its text needs: a plain
    row would give them all the same width and cut the longest."""
    widths = [width(context, text) for text in texts]
    cells = []
    for number in range(len(texts) - 1):
        layout = layout.split(factor=widths[number] / sum(widths[number:]))
        cells.append(layout.row())
    cells.append(layout.row())
    return cells
