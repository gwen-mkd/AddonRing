# AddonRing - Copyright (C) 2026 gwen-mkd - https://github.com/gwen-mkd/AddonRing
# SPDX-License-Identifier: GPL-3.0-or-later
# This attribution must be preserved (section 7(b) of the license): see NOTICE. It
# applies to every file of this extension.
#
# Extension entry point: Blender calls register()/unregister().
# Kept short on purpose (modular code rule): each responsibility lives in
# its own module, this file only wires them in the right order.
from .modules import (auto_check, blender_update_operators, catalog_operators,
                      clean_panels_operators, download_operators, install_operators,
                      launcher_icons, operators, panel, preferences, properties,
                      refresh_operators, release_watch, repository_menu, row_operators,
                      trial_operators, update_operators, worker)

# Registration order: preferences, icon previews and properties first, because
# the operators and the panel read them. Unregistration runs in reverse.
MODULES = (preferences, launcher_icons, properties, operators, worker, blender_update_operators,
           catalog_operators, clean_panels_operators, install_operators, row_operators,
           trial_operators, refresh_operators, download_operators, update_operators,
           repository_menu, panel, release_watch, auto_check)


def register():
    for module in MODULES:
        module.register()


def unregister():
    for module in reversed(MODULES):
        module.unregister()
