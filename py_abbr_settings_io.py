# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""El archivo de configuración tal como lo lee y lo escribe el diálogo, sin Qt.

Lee y escribe abbreviations.toml (load_config, dump_config), revisa cada abreviatura
(entry_problems), ordena la lista, guarda el estado del diálogo y hace las copias de
seguridad antes de cada guardado. Estaba dentro de py_abbr_settings.py; aparte, se
puede usar y probar sin la interfaz.
"""

import json
import re
import shutil
import sys
import time
import tomllib
from collections import Counter
from pathlib import Path

from py_abbr_ai import AI_DEFAULTS, ai_settings
from py_abbr_config import (
    CLIPBOARD_DEFAULTS,
    DEFAULT_PREFIX,
    DIALOG_FILE,
    EXAMPLE_CONFIG,
    STATE_DIR,
    WINDOW_DEFAULTS,
    Added,
    Usage,
    as_list,
    clipboard_settings,
    private_dir,
    setting,
    toml_key,
    toml_str,
    window_settings,
)
from py_abbr_filters import deaccent
from py_abbr_i18n import tr
from py_abbr_template import CMD_TIMEOUT

KEY_RE = re.compile(r"^\S+$")


def entry_problems(e: dict, key_counts: Counter) -> dict[str, str]:
    """What stops e from being saved, by field (key, text, when); key_counts counts the
    lowercase names of all abbreviations, to find the ones defined twice."""
    problems = {}
    key = e["key"]
    if not key:
        problems["key"] = tr("An abbreviation has no name.")
    elif not KEY_RE.match(key):
        problems["key"] = tr("“{}” contains spaces; abbreviations must be one word.").format(key)
    elif key_counts[key.lower()] > 1:
        problems["key"] = tr("“{}” is defined twice (names are case-insensitive).").format(key)
    if not e["text"] and not e.get("ai"):
        problems["text"] = tr("“{}” has an empty expansion.").format(key)
    try:
        re.compile(e.get("when") or "")
    except re.error as ex:
        problems["when"] = tr("“{}”: the “Suggest when” pattern is not valid: {}").format(key, ex)
    return problems


# ---------------------------------------------------------------- TOML I/O


# [settings] with their defaults, as the program reads them (py_abbr_config.Config)
SETTING_DEFAULTS = {
    "prefix": DEFAULT_PREFIX, "min_prefix_chars": 2, "cmd_timeout": float(CMD_TIMEOUT), "notify": True,
    "rank_by_use": True, "fuzzy": True, "restore_clipboard": True,
    "erase_after_paste": False, "quick_phrase": False, "language": "auto",
}


def load_config(path) -> tuple[dict, list[dict]]:
    """The settings and the abbreviations of path. A file written by hand may lack
    any of them, or have a value of the wrong type: those get their defaults."""
    data = tomllib.loads(path.read_text())
    table = lambda name: data.get(name) if isinstance(data.get(name), dict) else {}  # noqa: E731
    raw = table("settings")
    settings = dict(raw)  # (lo que no se conoce se conserva, como antes)
    for key, default in SETTING_DEFAULTS.items():
        settings[key] = setting(raw, key, default)
    for key in ("disabled_groups", "emoji_languages"):
        settings[key] = as_list(raw.get(key))
    settings["paste_keys"] = table("paste_keys")
    settings["window"] = window_settings(table("window"), raw)
    settings["clipboard"] = clipboard_settings(table("clipboard"))
    settings["ai"] = ai_settings(table("ai"))
    settings.pop("tray_icon", None)  # ahora está en [window]
    entries = []
    for key, val in table("abbr").items():
        if isinstance(val, str):
            val = {"text": val}
        if not isinstance(val, dict):
            continue  # ni texto ni tabla: el programa tampoco la lee
        entries.append({
            "key": key,
            "text": val.get("text", ""),
            "description": val.get("description", ""),
            "icon": val.get("icon", ""),
            "lazy": bool(val.get("lazy", False)),
            "keywords": " ".join(as_list(val.get("keywords"))),
            "format": val.get("format", ""),
            "aliases": " ".join(as_list(val.get("aliases"))),
            "group": val.get("group", ""),
            "action": val.get("action", ""),
            "when": val.get("when", ""),
            "apps": " ".join(as_list(val.get("apps"))),
            "propagate_case": bool(val.get("propagate_case", False)),
            "ai": val.get("ai", ""),
            "fallback": bool(val.get("fallback", False)),
        })
    return settings, entries


def doc_header() -> list[str]:
    """Leading comment block of the bundled example config (placeholder reference)."""
    lines = []
    try:
        for line in EXAMPLE_CONFIG.read_text().splitlines():
            if not line.startswith("#"):
                break
            lines.append(line)
    except OSError:
        pass
    return lines


def dump_config(settings: dict, entries: list[dict]) -> str:
    out = doc_header() + [
        "# Written by py_abbr_settings.py; comments below this header are not preserved.",
        "",
        "[settings]",
        f"prefix = {toml_str(settings['prefix'])}",
        f"min_prefix_chars = {settings['min_prefix_chars']}",
        f"cmd_timeout = {settings['cmd_timeout']}",
        f"notify = {'true' if settings['notify'] else 'false'}",
        f"rank_by_use = {'true' if settings.get('rank_by_use', True) else 'false'}",
        f"fuzzy = {'true' if settings.get('fuzzy', True) else 'false'}",
        f"restore_clipboard = {'true' if settings.get('restore_clipboard', True) else 'false'}",
        f"erase_after_paste = {'true' if settings.get('erase_after_paste', False) else 'false'}",
        f"quick_phrase = {'true' if settings.get('quick_phrase', False) else 'false'}",
        f"language = {toml_str(settings.get('language', 'auto'))}",
        "emoji_languages = [" + ", ".join(toml_str(x) for x in settings.get("emoji_languages", [])) + "]",
        "disabled_groups = [" + ", ".join(toml_str(g) for g in settings.get("disabled_groups", [])) + "]",
    ]
    window = settings.get("window") or WINDOW_DEFAULTS
    out += ["", "[window]"]
    for key, default in WINDOW_DEFAULTS.items():
        value = window.get(key, default)
        if isinstance(default, bool):
            out.append(f"{key} = {'true' if value else 'false'}")
        elif isinstance(default, str):
            out.append(f"{key} = {toml_str(value)}")
        else:
            out.append(f"{key} = {value}")
    clipboard = settings.get("clipboard") or CLIPBOARD_DEFAULTS
    out += ["", "[clipboard]"]
    for key, default in CLIPBOARD_DEFAULTS.items():
        value = clipboard.get(key, default)
        if isinstance(default, bool):
            out.append(f"{key} = {'true' if value else 'false'}")
        elif isinstance(default, str):
            out.append(f"{key} = {toml_str(value)}")
        elif isinstance(default, list):
            out.append(f"{key} = [" + ", ".join(toml_str(v) for v in value) + "]")
        else:
            out.append(f"{key} = {value}")
    ai = settings.get("ai") or AI_DEFAULTS
    out += ["", "[ai]"]
    for key, default in AI_DEFAULTS.items():
        value = ai.get(key, default)
        out.append(f"{key} = {toml_str(value) if isinstance(default, str) else value}")
    if settings.get("paste_keys"):
        out += ["", "[paste_keys]"]
        out += [f"{toml_key(app)} = {toml_str(keys)}" for app, keys in settings["paste_keys"].items()]
    out += ["", "[abbr]"]
    # plain key = value pairs must precede sub-tables in TOML
    simple = [e for e in entries if not has_extras(e)]
    tables = [e for e in entries if has_extras(e)]
    for e in simple + tables:
        out += entry_toml(e)
    return "\n".join(out) + "\n"


EXTRAS = ("description", "icon", "lazy", "keywords", "format", "aliases", "group", "action",
          "when", "apps", "propagate_case", "ai", "fallback")


def has_extras(e: dict) -> bool:
    """Whether the abbreviation needs a table of its own, not only key = text."""
    return any(e.get(f) for f in EXTRAS)


def entry_toml(e: dict) -> list[str]:
    """The lines of one abbreviation, under [abbr] (a table, when it has more than text)."""
    if not has_extras(e):
        return [f"{toml_key(e['key'])} = {toml_str(e['text'])}"]
    out = ["", f"[abbr.{toml_key(e['key'])}]"]
    if e.get("ai"):  # la instrucción para Claude; text es lo que se manda, si no es {input}
        out.append(f"ai = {toml_str(e['ai'])}")
    if e["text"] or not e.get("ai"):
        out.append(f"text = {toml_str(e['text'])}")
    if e.get("description"):
        out.append(f"description = {toml_str(e['description'])}")
    if e.get("icon"):
        out.append(f"icon = {toml_str(e['icon'])}")
    if e.get("lazy"):
        out.append("lazy = true")
    if e.get("fallback"):
        out.append("fallback = true")
    if e.get("keywords"):
        out.append(f"keywords = {toml_str(e['keywords'])}")
    if e.get("format"):
        out.append(f"format = {toml_str(e['format'])}")
    if e.get("aliases"):
        out.append("aliases = [" + ", ".join(toml_str(a) for a in as_list(e["aliases"])) + "]")
    for name in ("group", "action", "when"):
        if e.get(name):
            out.append(f"{name} = {toml_str(e[name])}")
    if e.get("apps"):
        out.append("apps = [" + ", ".join(toml_str(a) for a in as_list(e["apps"])) + "]")
    if e.get("propagate_case"):
        out.append("propagate_case = true")
    return out


# ---------------------------------------------------------------- dialog


# the orders of the list of abbreviations (the menu beside the filter)
SORTS = (("group", "By group"), ("file", "As in the file"), ("name", "By name"),
         ("added", "Newest first"), ("used", "Most used"), ("last", "Last used"))


def entry_order(entries: list[dict], sort: str):
    """A key for sorting the indexes of entries: by name, date added, use or file."""
    if sort == "name":
        return lambda i: (deaccent(entries[i]["key"]).lower(), i)
    if sort == "added":
        dates = Added().load() or {}
        now = time.time()
        # sin fecha conocida (0): las de antes; sin registrar aún: nuevas, de ahora
        return lambda i: (-dates.get(entries[i]["key"].lower(), now), i)
    if sort in ("used", "last"):
        data = Usage().load()
        field = "count" if sort == "used" else "last"
        return lambda i: (-data.get(entries[i]["key"].lower(), {}).get(field, 0), i)
    return lambda i: i  # in the file, and within each group


def load_dialog_state() -> dict:
    try:
        return dict(json.loads(DIALOG_FILE.read_text()))
    except (OSError, ValueError, TypeError):
        return {}


def save_dialog_state(**values) -> None:
    state = load_dialog_state()
    state.update(values)
    try:
        DIALOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        DIALOG_FILE.write_text(json.dumps(state, indent=1))
    except OSError as e:
        print(f"cannot save the dialog state: {e}", file=sys.stderr)


BACKUPS_DIR = STATE_DIR / "backups"


BACKUPS_KEPT = 20


def back_up(path: Path, folder: Path | None = None, kept: int = BACKUPS_KEPT) -> Path | None:
    """A dated copy of path in folder (when it differs from the newest one there); only
    the newest kept stay. The copy, or None if none was needed."""
    folder = folder or BACKUPS_DIR
    private_dir(folder)
    copies = backups(folder)
    if copies and copies[0].read_bytes() == path.read_bytes():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = folder / f"{path.stem}-{stamp}.toml"
    n = 1
    while target.exists():  # dos guardados en el mismo segundo
        target = folder / f"{path.stem}-{stamp}-{n}.toml"
        n += 1
    shutil.copy2(path, target)
    target.chmod(0o600)  # (copy2 copia también el modo: una configuración de 0644)
    for old in backups(folder)[kept:]:
        old.unlink(missing_ok=True)
    return target


def backups(folder: Path | None = None) -> list[Path]:
    """The dated copies, the newest first."""
    folder = folder or BACKUPS_DIR
    return sorted(folder.glob("abbreviations-*.toml"), key=lambda p: p.stat().st_mtime_ns,
                  reverse=True) if folder.is_dir() else []
