"""Which lines pass the filters above the list. Pure Python (no bpy)."""
from .report import FILTER_ALL


def is_visible(row_type: str, ignored: bool, categories: list[str], texts: str,
               type_filter: str, category_filter: str, show_ignored: bool, search: str,
               repository_shown: bool = True, only_updates: bool = False,
               has_update: bool = False) -> bool:
    """Filters above the list. Kept here, outside bpy, to be unit-tested."""
    if not repository_shown or (only_updates and not has_update):
        return False
    # Never both together: the ignored lines, or all the others.
    if ignored != show_ignored:
        return False
    if type_filter not in (FILTER_ALL, row_type):
        return False
    if category_filter != FILTER_ALL and category_filter not in categories:
        return False
    return all(word in texts.lower() for word in search.lower().split())
