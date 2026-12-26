"""The single list of the window: one line per plugin or product,
with one action, and its versions under an arrow.

It joins what is installed, what the hub folder holds and what the last
Refresh read on Superhive. A line ("head") is an installed plugin, a plugin
of the hub, or a Superhive product; its "children" are the plugin files that
can be installed, from the hub or from Superhive.
Pure Python (no bpy): nothing is written here.
"""
from pathlib import Path, PurePosixPath

from . import (blender_repos, hub_catalog, hub_index, installed_scan, item_types, matching, report,
               repositories, superhive_files, sync_plan, versions)
from .hub_index import TYPE_PLUGIN
from .version_compare import (STATE_BLENDER_EXTENSIONS, STATE_IGNORED, STATE_INCOMPATIBLE,
                              STATE_NOT_IN_HUB, STATE_OLD_COPY,
                              STATE_ON_TRIAL, STATE_UP_TO_DATE, compare_versions,
                              format_blender_range, format_version, parse_version,
                              pick_best_hub_entry)

# A version that is only on Superhive is first saved in the hub: its button says
# "Download" (no hub_file yet), whatever comes next.
ACTION_UPDATE = "update"
ACTION_INSTALL = "install"
ACTION_DOWNLOAD = "download"
# Only on the installed version of an opened line, never on the line itself.
ACTION_UNINSTALL = "uninstall"
# Several plugins in one product: the versions are opened instead.
ACTION_CHOOSE = "choose"
IN_HUB = "in hub"
ON_SUPERHIVE = "Superhive"
NOT_IN_HUB = "not in hub"
STATE_UPDATE = "Update available"
PLATFORM_LABELS = {"linux": "Linux", "macos": "macOS", "windows": "Windows"}
# More different zips than this is a course or an asset pack, not a plugin.
MAX_PLUGIN_SERIES = 6
CHILD_PREFIX = "child:"


def platform_text(platforms) -> str:
    return ", ".join(PLATFORM_LABELS.get(name, name) for name in platforms or [])


def link_entries(hub_entries: list[dict], catalog: dict, metadata: dict) -> list[dict]:
    """Hub entries with "slug" and "file_id", zips copied by hand included.

    hub.json knows the files the hub downloaded. A zip copied by hand is
    linked by its folder, or by its exact file name on Superhive.
    """
    by_name: dict[str, set] = {}
    for slug in catalog["products"]:
        for file in hub_catalog.product_files(catalog, slug):
            by_name.setdefault(str(file.get("filename")), set()).add((slug, file.get("file_id")))
    ids = {entry.get("relative_path"): entry.get("file_id") for entry in metadata.values()
           if isinstance(entry, dict)}
    linked = []
    for entry in hub_entries:
        named = by_name.get(entry["filename"], set())
        folder = entry.get("product_dir", "")
        slug = entry.get("product_slug") or (folder if folder in catalog["products"] else "")
        if not slug and len({name for name, _id in named}) == 1:
            slug = next(iter(named))[0]
        file_id = ids.get(entry.get("relative_path")) or next(
            (known for name, known in named if name == slug), None)
        linked.append(dict(entry, slug=slug, file_id=file_id, title=entry.get("title")
                           or hub_catalog.product_name(catalog, slug)))
    return linked


class _Context:
    """What every line needs, read once."""

    def __init__(self, catalog, blender_version, platform, present_ids, entries):
        self.catalog = catalog
        self.blender = blender_version
        self.platform = platform
        self.present_ids = present_ids | {entry["file_id"] for entry in entries
                                          if entry["file_id"] is not None}
        self.names: dict[str, set] = {}
        for entry in entries:
            self.names.setdefault(entry["slug"], set()).add(entry["filename"])
        self._remote: dict[str, list] = {}

    def remote(self, slug: str) -> list[dict]:
        if not slug or hub_catalog.is_course(self.catalog, slug) or (
                hub_catalog.is_product_ignored(self.catalog, slug)):
            return []
        if slug not in self._remote:
            self._remote[slug] = superhive_files.plugin_files(
                self.catalog, slug, self.present_ids, self.names.get(slug, set()),
                self.blender, self.platform)
        return self._remote[slug]


def _newer(version, than) -> bool:
    return bool(version) and (parse_version(than) is None or compare_versions(than, version) == -1)


def _best_remote(files: list[dict]) -> dict | None:
    """Highest version that fits; the newest upload when no name tells one."""
    usable = [file for file in files if not file["problem"] and not file["unfinished"]]
    named = [file for file in usable if parse_version(file["version"]) is not None]
    best = None
    for file in named:
        if best is None or compare_versions(best["version"], file["version"]) == -1:
            best = file
    return best or (usable[0] if usable else None)


def _child(head_key: str, **fields) -> dict:
    row = {"key": "", "group": head_key, "child": True, "name": "", "item_type": TYPE_PLUGIN,
           "installed_version": "", "available": "", "state": "", "action": "", "problem": "",
           "issue": "", "hub_file": "", "filename": "", "file_id": 0, "order_item_id": 0,
           "size": 0, "size_text": "", "version_title": "", "blender_min": "",
           "blender_range": "", "install_dir": ""}
    row.update(fields)
    return row


def _children(head: dict, hub_entries: list[dict], remote: list[dict],
              context: _Context, installed_version=None) -> list[dict]:
    """Every plugin file of a line, newest version first, and the installed
    version with its Uninstall, even when no file of it is left.

    A file of another system can only be kept in the hub, never installed.
    """
    rows = []
    # The same version has one file per system: only ours is the installed one.
    listed = False
    for version in versions.build_version_rows(hub_entries, installed_version, context.blender,
                                               context.platform):
        system = "" if version["platforms"] == "any" else platform_text(
            version["platforms"].split(", "))
        other_system = version["problem"] == versions.PROBLEM_PLATFORM
        installed = version["installed"] and not other_system and not listed
        listed = listed or installed
        action = (ACTION_UNINSTALL if installed else ""
                  if other_system or version["issue"] or version["installed"]
                  else ACTION_INSTALL)
        rows.append((version["version"], bool(version["problem"]), _child(
            head["key"], key=CHILD_PREFIX + version["hub_file"],
            name=" · ".join(part for part in (version["version"], system) if part),
            installed_version="installed" if installed else "", available=IN_HUB,
            install_dir=head["install_dir"] if installed else "",
            action=action, hub_file=version["hub_file"],
            filename=PurePosixPath(version["hub_file"]).name,
            problem="" if other_system else version["problem"],
            issue=version["issue"], size=version["size"],
            blender_range=version["blender_range"])))
    for file in remote:
        name = file["version"] or file["filename"]
        system = "macOS (Intel)" if file["intel_mac"] else platform_text(file["platforms"])
        other_system = file["problem"] == superhive_files.OTHER_SYSTEM
        rows.append((file["version"], bool(file["problem"]), _child(
            head["key"], key=f"{CHILD_PREFIX}superhive:{file['file_id']}",
            name=" · ".join(part for part in (name, system) if part), available=ON_SUPERHIVE,
            action=ACTION_DOWNLOAD if other_system else "" if file["problem"] else ACTION_INSTALL,
            filename=file["filename"], file_id=file["file_id"],
            order_item_id=file["order_item_id"], size_text=file["size_text"],
            problem="" if other_system else file["problem"],
            version_title=file["version_title"],
            blender_min=file["blender_min"])))
    if head["install_kind"] and not listed:
        text = format_version(installed_version)
        rows.append((text, False, _child(
            head["key"], key=f"{CHILD_PREFIX}{head['key']}:installed", name=text,
            installed_version="installed", action=ACTION_UNINSTALL,
            install_dir=head["install_dir"],
            available="" if head["official"] else NOT_IN_HUB)))
    # Same version: the file that fits first, then the one already in the hub.
    rows.sort(key=lambda row: row[1])
    rows.sort(key=lambda row: parse_version(row[0]) or (), reverse=True)
    return [row for _version, _problem, row in rows]


def _head(key: str, name: str, item_type: str, slug: str = "", **fields) -> dict:
    row = {"key": key, "plugin_id": key, "group": key, "child": False,
           "name": name, "item_type": item_type, "slug": slug, "title": "", "installed_version": "-", "available": "", "state": "",
           "action": "",
           "note": "", "problem": "", "issue": "", "ignored": False, "categories": [],
           "install_kind": "", "install_dir": "", "official": False, "on_trial": False,
           "can_try": False, "blender_range": "", "versions": [], "paths": [], "hub_file": "",
           "filename": "", "file_id": 0, "order_item_id": 0, "size": 0, "size_text": "",
           "version_title": "", "blender_min": "", "whole_product": True,
           "source": repositories.HUB}
    row.update(fields)
    return row


def _offer(head: dict, hub_best: dict | None, remote: list[dict], installed_version) -> None:
    """Fill "available" and the action of a plugin line: hub first, Superhive
    when it has a newer version."""
    far = _best_remote(remote)
    hub_version = hub_best.get("version") if hub_best else None
    if far and (hub_best is None or _newer(far["version"], hub_version)):
        head.update(available=far["version"] or ON_SUPERHIVE, file_id=far["file_id"],
                    order_item_id=far["order_item_id"], filename=far["filename"],
                    size_text=far["size_text"], version_title=far["version_title"],
                    blender_min=far["blender_min"])
        offered = far["version"]
    elif hub_best:
        path = hub_best["relative_path"]
        head.update(available=format_version(hub_version), hub_file=path,
                    filename=hub_best["filename"], size=hub_best.get("size", 0),
                    issue=versions.install_issue(hub_best))
        offered = hub_version
    else:
        return
    if installed_version is None:
        head["action"] = "" if head["issue"] else ACTION_INSTALL
    elif offered and _newer(offered, installed_version) and not head["issue"]:
        head["action"] = ACTION_UPDATE


def _offer_of_blender(head: dict, plugin: dict, repository: dict, context) -> None:
    """The newest version of the online repository this plugin comes from."""
    offer = blender_repos.offered(repository.get("directory", ""), plugin.get("id", ""),
                                  context.blender, context.platform)
    if offer:
        head["available"] = offer["version"]
        if plugin.get("version") and _newer(offer["version"], plugin["version"]):
            head.update(action=ACTION_UPDATE, state=STATE_UPDATE, size=offer["size"])


def _note(hub_entries, remote, hub_best, context) -> str:
    """What a closed line would hide: a newer version that does not fit."""
    offered = [(entry["version"], versions.version_problem(entry, context.blender,
                                                           context.platform))
               for entry in hub_entries]
    offered += [(file["version"], file["problem"]) for file in remote]
    best = _best_remote(remote)
    usable = [entry["version"] for entry in (hub_best, best) if entry and entry["version"]]
    blocked = [(version, problem) for version, problem in offered
               if problem not in ("", None, versions.PROBLEM_PLATFORM,
                                  superhive_files.OTHER_SYSTEM)
               and all(_newer(version, known) for known in usable)]
    if hub_best is None and best is None:
        return "No version fits this Blender and system" if offered else ""
    if not blocked:
        return ""
    version, problem = blocked[0]
    return f"Newer version: {format_version(version)} ({problem})"


def _installed_slug(plugin: dict, entries: list[dict], catalog: dict, mapping: dict) -> str:
    """Superhive product of an installed plugin: by its hub files, else by the
    name of the product or of its files."""
    for entry in entries:
        if entry["slug"]:
            return entry["slug"]
    plugin_id = matching.normalize_id(plugin.get("id"))
    letters = plugin_id.replace("_", "")
    for slug in catalog["products"]:
        title = hub_catalog.product_name(catalog, slug).strip().lower()
        if mapping.get(title) == plugin_id or matching.normalize_id(slug) == plugin_id:
            return slug
    for slug in catalog["products"]:
        if letters and any(superhive_files.loose_series(str(file.get("filename"))) == letters
                           for file in hub_catalog.product_files(catalog, slug)):
            return slug
    return ""


def _own_remote(files: list[dict], entries: list[dict], plugin_id: str) -> list[dict]:
    """Superhive files of this plugin among those of its product: same series
    as its hub files, else as its id, else the only series there is."""
    series = {superhive_files.loose_series(entry["filename"]) for entry in entries}
    series.add(matching.normalize_id(plugin_id).replace("_", ""))
    own = [file for file in files if file["series"] in series]
    if own or entries:
        return own
    return files if len({file["series"] for file in files}) == 1 else []


def installed_rows(installed, entries, mapping, context, declared) -> tuple[list, set]:
    """Lines of the installed plugins, and the hub files they use."""
    rows, used = [], set()
    official_repos = {module for module, info in declared.items() if info["official"]}
    for plugin, key in zip(installed, matching.line_keys(installed)):
        base = report.build_row(plugin, entries, mapping, context.blender, context.catalog,
                                context.platform, official_repos)
        matched = [entry for entry in entries if entry["relative_path"] in base["matched_files"]]
        slug = _installed_slug(plugin, matched, context.catalog, mapping)
        source = repositories.source_of(plugin, bool(matched or slug), declared)
        if source in (repositories.BUILT_IN, repositories.OWN):
            # Neither ours to update nor to uninstall: no version under it.
            rows.append(_head(key, base["name"], TYPE_PLUGIN, plugin_id=base["key"],
                              source=source, state=(
                base["state"] if base["ignored"] else
                repositories.state_of(plugin, source)), **{name: base[name] for name in (
                    "installed_version", "ignored", "categories", "install_kind",
                    "install_dir", "blender_range")}))
            continue
        used.update(base["matched_files"])
        remote = [] if base["official"] else _own_remote(context.remote(slug), matched,
                                                         plugin.get("id", ""))
        best = pick_best_hub_entry(matched, context.blender, context.platform)
        head = _head(key, base["name"], TYPE_PLUGIN, slug, plugin_id=base["key"], source=source, **{
            name: base[name] for name in (
                "installed_version", "state", "ignored", "categories", "install_kind",
                "install_dir", "official", "on_trial", "can_try", "blender_range", "versions")})
        if not base["ignored"] and matching.is_old_copy(plugin, matched, installed):
            head["state"] = STATE_OLD_COPY
        elif not base["ignored"] and not base["official"]:
            _offer(head, best, remote, plugin.get("version"))
            head["note"] = _note(matched, remote, best, context)
            if head["state"] not in (STATE_ON_TRIAL, STATE_INCOMPATIBLE):
                head["state"] = (STATE_UPDATE if head["action"] else STATE_UP_TO_DATE
                                 if matched or remote or head["state"] == STATE_UP_TO_DATE
                                 else STATE_BLENDER_EXTENSIONS
                                 if declared.get(source, {}).get("remote") else STATE_NOT_IN_HUB)
        if (source in declared and declared[source]["remote"] and not base["ignored"]
                and head["state"] != STATE_OLD_COPY):
            _offer_of_blender(head, plugin, declared[source], context)
        rows.append(head)
        rows += _children(head, [] if base["official"] else matched, remote, context,
                          plugin.get("version"))
    return rows, used


def _plugin_groups(entries, catalog) -> list[tuple[bool, list[dict]]]:
    """Hub files of the plugins that are not installed, one line per plugin:
    same id, or same name in one product (its author changed the id)."""
    first_id: dict[tuple, str] = {}
    groups: dict[tuple, list] = {}
    for entry in entries:
        ignored = hub_catalog.is_ignored(catalog, hub_catalog.file_key(entry["relative_path"]))
        own_id = entry.get("id") or entry["relative_path"]
        name = "".join(letter for letter in str(entry.get("name", "")).lower()
                       if letter.isalnum())
        if entry["slug"] and name:
            own_id = first_id.setdefault((entry["slug"], name), own_id)
        groups.setdefault((own_id, ignored), []).append(entry)
    return [(ignored, members) for (_id, ignored), members in groups.items()]


def hub_plugin_rows(entries, context) -> list[dict]:
    rows = []
    for ignored, members in _plugin_groups(entries, context.catalog):
        best = pick_best_hub_entry(members, context.blender, context.platform)
        shown = best or max(members, key=versions.sort_key)
        slug = next((entry["slug"] for entry in members if entry["slug"]), "")
        remote = [] if ignored else _own_remote(context.remote(slug), members,
                                                shown.get("id", ""))
        key = hub_catalog.file_key(shown["relative_path"])
        head = _head(key, shown.get("name") or shown["filename"], TYPE_PLUGIN, slug,
                     state=STATE_IGNORED if ignored else report.STATE_NOT_INSTALLED,
                     ignored=ignored, title=shown.get("title", ""),
                     blender_range=format_blender_range(shown.get("blender_min"),
                                                        shown.get("blender_max")),
                     paths=[entry["relative_path"] for entry in members],
                     versions=versions.build_version_rows(members, None, context.blender,
                                                          context.platform))
        if ignored:
            head.update(available=format_version(shown.get("version")),
                        hub_file=shown["relative_path"], size=shown.get("size", 0))
        else:
            _offer(head, best, remote, None)
            head["note"] = _note(members, remote, best, context)
            if not head["available"]:
                head.update(available=format_version(shown.get("version")),
                            hub_file=shown["relative_path"], size=shown.get("size", 0))
        rows += [head] + _children(head, members, remote, context)
    return rows


def guess_product_type(catalog: dict, slug: str, entries: list[dict]) -> str:
    """Type shown for a product nobody typed: what its hub files are, else a
    guess from its file names. Never stored."""
    if hub_catalog.is_course(catalog, slug):
        return item_types.COURSE
    chosen = hub_catalog.product_type(catalog, slug)
    if chosen:
        return chosen
    if entries:
        types = [entry["type"] for entry in entries]
        return "asset" if "asset" in types else types[0]
    files = hub_catalog.product_files(catalog, slug)
    kinds = [sync_plan.file_kind(str(file["filename"])) for file in files]
    addons = [file for file in files if sync_plan.looks_like_addon(str(file["filename"]))]
    series = {superhive_files.loose_series(str(file["filename"])) for file in addons}
    if addons and len(series) <= MAX_PLUGIN_SERIES:
        return TYPE_PLUGIN
    videos = kinds.count(sync_plan.KIND_COURSE)
    if (len(series) > MAX_PLUGIN_SERIES or videos * 2 > len(kinds)
            or sync_plan.course_reasons(hub_catalog.product_name(catalog, slug), [])):
        return item_types.COURSE
    return "doc" if kinds and not {sync_plan.KIND_ASSET, sync_plan.KIND_PLUGIN,
                                   sync_plan.KIND_EXTRA} & set(kinds) else "asset"


def product_rows(slugs_with_plugin: set, other_entries: list[dict], context) -> list[dict]:
    """Superhive products without a plugin line: not downloaded yet, or not a
    plugin. Hub files that are no plugin are shown on the line of their product."""
    rows, catalog = [], context.catalog
    by_slug: dict[str, list] = {}
    for entry in other_entries:
        by_slug.setdefault(entry["slug"], []).append(entry)
    for slug in catalog["products"]:
        files, entries = hub_catalog.product_files(catalog, slug), by_slug.get(slug, [])
        named = hub_catalog.product_name(catalog, slug)
        if slug in slugs_with_plugin or not (
                named or entries or hub_catalog.stored_status(catalog, slug)):
            continue
        by_slug.pop(slug, None)
        ignored = hub_catalog.is_product_ignored(catalog, slug)
        remote = context.remote(slug)
        item_type = guess_product_type(catalog, slug, entries)
        key = hub_catalog.product_key(slug)
        present = {entry["filename"] for entry in entries}
        missing = [file for file in files if file.get("file_id") not in context.present_ids
                   and file.get("filename") not in present]
        head = _head(key, named or slug, item_type, slug, ignored=ignored,
                     categories=[str(name) for name in
                                 catalog["products"][slug].get("categories") or []],
                     paths=[entry["relative_path"] for entry in entries],
                     hub_file=entries[0]["relative_path"] if entries else "",
                     size=sum(entry.get("size", 0) for entry in entries),
                     available=IN_HUB if entries else ON_SUPERHIVE if missing
                     else "downloaded" if files else "no file",
                     state=STATE_IGNORED if ignored else report.STATE_BACKUP if entries
                     or (files and not missing) else report.STATE_NOT_DOWNLOADED)
        rows.append(head)
        if ignored:
            continue
        if item_type == TYPE_PLUGIN and remote:
            if len({file["series"] for file in remote if not file["problem"]}) > 1:
                head["action"] = ACTION_CHOOSE
            else:
                _offer(head, None, remote, None)
            head["note"] = _note([], remote, None, context)
            rows += _children(head, [], remote, context)
        if not head["action"] and missing:
            head["action"] = ACTION_DOWNLOAD
    for entries in by_slug.values():
        rows += [_file_row(entry, context) for entry in entries]
    return rows


def _file_row(entry: dict, context) -> dict:
    """A hub file that is no plugin and has no line of its own product."""
    path = entry["relative_path"]
    key = hub_catalog.file_key(path)
    ignored = hub_catalog.is_ignored(context.catalog, key)
    return _head(key, entry["filename"], entry["type"], entry["slug"], ignored=ignored,
                 available=IN_HUB, paths=[path], hub_file=path, size=entry.get("size", 0),
                 filename=entry["filename"], whole_product=False, title=entry["title"],
                 state=STATE_IGNORED if ignored else report.STATE_BACKUP)


def build_rows(installed, hub_entries, mapping, catalog, metadata, present_ids,
               blender_version=None, platform=None, declared=None) -> list[dict]:
    """Every line, sorted by name, each followed by its versions."""
    entries = link_entries(hub_entries, catalog, metadata)
    context = _Context(catalog, blender_version, platform, present_ids, entries)
    for entry in entries:
        entry["type"] = (item_types.COURSE if hub_catalog.is_course(catalog, entry["slug"])
                         else hub_catalog.item_type(catalog, entry["relative_path"],
                                                    entry["guessed_type"]))
    plugins = [entry for entry in entries if entry["type"] == TYPE_PLUGIN]
    rows, used = installed_rows(installed, plugins, mapping, context, declared or {})
    rows += hub_plugin_rows([entry for entry in plugins
                             if entry["relative_path"] not in used], context)
    heads = [row for row in rows if not row["child"]]
    slugs = [row["slug"] for row in heads if row["slug"]]
    rows += product_rows(set(slugs), [entry for entry in entries
                                      if entry["type"] != TYPE_PLUGIN], context)
    children: dict[str, list] = {}
    for row in rows:
        if row["child"]:
            children.setdefault(row["group"], []).append(row)
        else:
            row["whole_product"] = row["whole_product"] and slugs.count(row["slug"]) <= 1
            row["title"] = row["title"] or hub_catalog.product_name(catalog, row["slug"])
    ordered = []
    for head in sorted((row for row in rows if not row["child"]),
                       key=lambda row: row["name"].lower()):
        own = children.get(head["key"], [])
        head["children"] = len(own)
        ordered += [head] + own
    return ordered


def read(addons_dir: Path | None, extensions_root: Path | None, hub_dir: Path,
         mapping_path: Path, blender_version, platform: str | None = None,
         declared: dict | None = None, built_in: list[dict] = ()) -> dict:
    """Everything the window shows, from the disk only: no network.

    declared: the repositories of Blender (see repositories.source_of);
    built_in: records of the enabled add-ons that come with Blender."""
    catalog = hub_catalog.load_catalog(hub_dir)
    metadata = hub_index.load_hub_metadata(hub_dir)
    present_ids = hub_index.present_file_ids(hub_dir, metadata)
    entries = hub_index.scan_hub(hub_dir)
    rows = build_rows(
        [*installed_scan.scan_installed(addons_dir, extensions_root), *built_in], entries,
        matching.load_mapping(mapping_path), catalog, metadata, present_ids, blender_version,
        platform, declared)
    sizes = report.folder_sizes(hub_dir)
    report.add_details(rows, hub_dir, sizes, catalog, present_ids)
    for row in rows:
        if not row["child"] and row["source"] in (repositories.BUILT_IN, repositories.OWN):
            row["hub_folder"] = row["install_dir"]
    return {"rows": rows, "repositories": repositories.choices(
                rows, catalog["repositories"], declared or {}), "categories": catalog["categories"],
            "category_icons": catalog["category_icons"], "labels": catalog["labels"],
            "hub_found": hub_dir.is_dir(), "hub_files": len(entries), "hub_size": sizes[""][0]}
