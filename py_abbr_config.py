# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""El archivo de configuración, y los usos de cada abreviatura para ordenarlas.
"""

import json
import math
import os
import re
import sys
import stat
import tempfile
import time
import tomllib
from pathlib import Path

import py_abbr_ai
from py_abbr_ai import AI_DEFAULTS, ai_settings
from py_abbr_i18n import set_language
from py_abbr_themes import THEMES
from py_abbr_themes import normalize as normalize_theme
from py_abbr_template import ABBR_TEXTS, CMD_TIMEOUT


HERE = Path(__file__).resolve().parent
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "py-abbr"
CONFIG_FILE = CONFIG_DIR / "abbreviations.toml"
EXAMPLE_CONFIG = HERE / "abbreviations.toml"
DEFAULT_PREFIX = "ex"
# applications (KWin resource class or desktop file name, lowercase) that paste with other keys;
# [paste_keys] in the config adds to and overrides these
TERMINAL_PASTE_KEYS = {app: "ctrl+shift+v" for app in (
    "konsole", "org.kde.konsole", "yakuake", "org.kde.yakuake", "kitty", "alacritty",
    "foot", "footclient", "wezterm", "org.wezfurlong.wezterm", "ghostty", "com.mitchellh.ghostty",
    "gnome-terminal-server", "org.gnome.terminal", "org.gnome.console", "kgx", "ptyxis",
    "org.gnome.ptyxis", "tilix", "com.gexperts.tilix", "terminator", "xterm", "hyper",
    "cool-retro-term", "contour", "rio",
)}


# la tabla [window]: solo para la ventana sin KRunner
WINDOW_DEFAULTS = {
    "font": "",               # family; "" = the font of the system
    "font_size": 0.0,         # points; 0 = the size of the system
    "color_scheme": "system",  # a theme of py_abbr_themes.THEMES
    "width": 680,             # pixels
    "rows": 10,               # results visible without scrolling
    "preview": True,          # the whole result under the list
    "hide_on_blur": True,     # close when another window gets the focus
    "tray_icon": True,        # the icon in the system tray
    "center": False,          # in the middle of the screen; if not, centred in its upper part
    "paste_delay": 0.5,       # seconds between closing the window and pasting
    # las teclas de la ventana, en el formato de QKeySequence ("Ctrl+Return")
    "key_copy": "Return",
    "key_paste": "Ctrl+Return",
    "key_plain": "Ctrl+Shift+Return",  # paste as plain text, also a formatted abbreviation
    "key_template": "Alt+T",
    "key_edit": "Alt+E",
    "key_settings": "Ctrl+,",
    "key_keep": "Ctrl+C",      # copy and keep the window open
    "key_new": "Ctrl+N",       # a new abbreviation, named as what is typed
    "key_pin": "Ctrl+P",       # pin or unpin an entry of the clipboard history
    "key_delete": "Shift+Del",  # delete an entry of the clipboard history
    "recent": False,           # show the last ones used when the window opens
    "recent_count": 10,        # how many of them
    # cómo se ve la lista (ideas de CopyQ, GPaste y clipmenu)
    "density": "normal",       # compact: one line per result; normal: two; roomy: two, spaced
    "numbers": True,           # the numbers of Alt+1…9
    "icons": True,             # the icon of each result
    "alternate_rows": False,   # every other row shaded
    "group_headers": True,     # the name of each group above its first result
    "key_hints": True,         # the line of keys at the bottom
    "preview_lines": 6,        # the height of the preview
    "preview_font": "mono",    # plain text in the preview: "mono" or "window" (its font)
    "opacity": 100,            # percent
    "corners": "round",        # "round" or "square"
    "border": True,            # a thin line around the window
    "shadow": True,            # a soft shadow around it
    "animate": True,           # fade in and out (not when Plasma's animations are off)
}
WINDOW_KEYS = ("key_copy", "key_paste", "key_plain", "key_keep", "key_template", "key_edit",
               "key_new", "key_settings", "key_pin", "key_delete")
HISTORY_KEYS = ("key_pin", "key_delete")  # only for the entries of the clipboard history
RECENT_RANGE = (1, 30)  # how many of the last used the window can show
PASTE_DELAY_RANGE = (0.1, 5.0)
COLOR_SCHEMES = THEMES  # los temas de color, de py_abbr_themes
WIDTH_RANGE = (400, 1600)
ROWS_RANGE = (3, 20)
DENSITIES = ("compact", "normal", "roomy")
PREVIEW_LINES_RANGE = (2, 20)
PREVIEW_FONTS = ("mono", "window")
OPACITY_RANGE = (70, 100)
CORNERS = ("round", "square")


def window_settings(table: dict, old: dict | None = None) -> dict:
    """The [window] table with every value checked; wrong ones fall back to the default.

    old is [settings], where tray_icon was before it moved to [window].
    """
    out = dict(WINDOW_DEFAULTS)
    if old and isinstance(old.get("tray_icon"), bool):
        out["tray_icon"] = old["tray_icon"]
    for key, default in WINDOW_DEFAULTS.items():
        value = table.get(key)
        if value is None:
            continue
        # un número donde va un número, etc.; lo demás se ignora
        if isinstance(default, bool):
            if isinstance(value, bool):
                out[key] = value
        elif isinstance(default, (int, float)):
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                out[key] = type(default)(value)
        elif isinstance(value, str):
            out[key] = value.strip()
    # light y dark (4.0, 4.1) son Breeze y Breeze Dark; un nombre desconocido, "system"
    out["color_scheme"] = normalize_theme(out["color_scheme"])
    out["width"] = min(max(out["width"], WIDTH_RANGE[0]), WIDTH_RANGE[1])
    out["rows"] = min(max(out["rows"], ROWS_RANGE[0]), ROWS_RANGE[1])
    out["recent_count"] = min(max(out["recent_count"], RECENT_RANGE[0]), RECENT_RANGE[1])
    out["font_size"] = 0.0 if out["font_size"] < 4 else min(out["font_size"], 72.0)
    # las opciones de la apariencia: fuera de su lista o de su rango, la de siempre
    for key, allowed in (("density", DENSITIES), ("preview_font", PREVIEW_FONTS),
                         ("corners", CORNERS)):
        if out[key].lower() not in allowed:
            out[key] = WINDOW_DEFAULTS[key]
        out[key] = out[key].lower()
    out["preview_lines"] = min(max(out["preview_lines"], PREVIEW_LINES_RANGE[0]),
                               PREVIEW_LINES_RANGE[1])
    out["opacity"] = min(max(out["opacity"], OPACITY_RANGE[0]), OPACITY_RANGE[1])
    out["paste_delay"] = round(min(max(out["paste_delay"], PASTE_DELAY_RANGE[0]),
                                   PASTE_DELAY_RANGE[1]), 2)
    # una tecla vacía es la de siempre; si dos acciones tienen la misma, la segunda vuelve a
    # la suya (Qt revisa luego que se entiendan)
    seen = set()
    for key in WINDOW_KEYS:
        text = out[key] or WINDOW_DEFAULTS[key]
        if text.lower() in seen:
            text = WINDOW_DEFAULTS[key]
        seen.add(text.lower())
        out[key] = text
    return out


# [clipboard] in the configuration
CLIPBOARD_DEFAULTS = {
    "history": "own",        # "own": py-abbr's history; "klipper": Plasma's, as before
    "max_items": 200,        # entries kept, not counting the pinned ones
    "max_size_mb": 5.0,      # bigger copies are not kept
    "images": True,          # also pictures
    "keep_contents": True,   # put the last entry back when the clipboard empties
    "primary": False,        # also the primary selection (what is only selected)
    "sync_selection": False,  # what is selected goes to the clipboard, and the other way
    "exclude": [],           # programs (window classes) whose copies are not kept
    "ignore": [],            # regular expressions: texts that match are not kept
    "max_age_days": 0,       # entries older than this are forgotten (pinned ones stay); 0: never
    "max_images_mb": 100,    # all the pictures together; past it the oldest go (pinned stay); 0: no limit
}
HISTORIES = ("own", "klipper")
MAX_ITEMS_RANGE = (10, 5000)
MAX_AGE_DAYS = 3650
MAX_IMAGES_MB = 100_000  # (100 GB: lo que pase de ahí es un error)


def clipboard_settings(table: dict) -> dict:
    """The [clipboard] table with every value checked; wrong ones are the default."""
    out = dict(CLIPBOARD_DEFAULTS)
    for key, default in CLIPBOARD_DEFAULTS.items():
        value = table.get(key)
        if value is None:
            continue
        if isinstance(default, bool):
            if isinstance(value, bool):
                out[key] = value
        elif isinstance(default, (int, float)):
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                out[key] = type(default)(value)
        elif key == "ignore":  # expresiones regulares: con sus mayúsculas, y solo las válidas
            if isinstance(value, list):
                out[key] = [str(v) for v in value if str(v).strip() and valid_regex(str(v))]
        elif isinstance(default, list):
            if isinstance(value, list):
                out[key] = [str(v).strip().lower() for v in value if str(v).strip()]
        elif isinstance(value, str):
            out[key] = value.strip().lower()
    if out["history"] not in HISTORIES:
        out["history"] = "own"
    out["max_items"] = min(max(out["max_items"], MAX_ITEMS_RANGE[0]), MAX_ITEMS_RANGE[1])
    out["max_size_mb"] = min(max(out["max_size_mb"], 0.1), 100.0)
    out["max_age_days"] = min(max(out["max_age_days"], 0), MAX_AGE_DAYS)
    out["max_images_mb"] = min(max(out["max_images_mb"], 0), MAX_IMAGES_MB)
    return out


def valid_regex(pattern: str) -> bool:
    try:
        re.compile(pattern)
        return True
    except re.error:
        return False


# ---------------------------------------------------------------- config


def private_dir(path: Path) -> Path:
    """path as a folder only the user can open: made 0700, or made so if it was more
    open (an old one of 0755). What is inside it is then safe from other users."""
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        if stat.S_IMODE(path.stat().st_mode) & 0o077:
            path.chmod(0o700)
    except OSError:
        pass  # (de otro dueño, o de solo lectura: se deja como está)
    return path


def atomic_write(path: Path, data: str | bytes, mode: int = 0o600) -> None:
    """Write path whole or not at all: a temporary file of its own in the same folder,
    then renamed over it. Another process (the runner, the window, fcitx5) never reads
    half a file, and two writers at once don't mix their bytes. The file is the user's
    only (0600) unless mode says otherwise: it may hold copies, answers or results."""
    # las carpetas nuevas, también privadas (las que ya existen no se tocan aquí)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.parent.is_relative_to(STATE_DIR):
        private_dir(path.parent)  # la del estado, aunque venga de una versión anterior
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb" if isinstance(data, bytes) else "w") as f:
            f.write(data)
        os.chmod(tmp, mode)  # mkstemp lo deja en 0600
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def setting(table, key: str, default):
    """table[key] if it has the type of default (a whole number where an int goes, any
    number where a float goes), else default: a wrong value in the file is ignored, it
    doesn't stop the rest from loading."""
    value = table.get(key, default) if isinstance(table, dict) else default
    if isinstance(default, bool):
        return value if isinstance(value, bool) else default
    if isinstance(default, int):
        if isinstance(value, float) and value.is_integer():
            value = int(value)  # 2.0 vale como 2
        return value if isinstance(value, int) and not isinstance(value, bool) else default
    if isinstance(default, float):
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
        return float(value) if ok else default
    return value if isinstance(value, type(default)) else default


def as_list(value) -> list[str]:
    """A TOML list, or a string of words separated by spaces or commas."""
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()]
    return [w for w in re.split(r"[\s,]+", str(value or "")) if w]


STATE_DIR = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "py-abbr"
USAGE_FILE = STATE_DIR / "usage.json"
# lo que dura lo que dura la sesión del programa: en la carpeta de la sesión (se vacía al
# salir de ella), y el programa lo borra al arrancar
RUNTIME_DIR = Path(os.environ.get("XDG_RUNTIME_DIR") or STATE_DIR) / "py-abbr"
SETTINGS_TAB_FILE = RUNTIME_DIR / "settings-tab"  # the last tab of the settings dialog
ADDED_FILE = STATE_DIR / "added.json"  # when each abbreviation appeared
DIALOG_FILE = STATE_DIR / "dialog.json"  # what the settings dialog remembers (the order)
USAGE_HALF_LIFE = 30  # days for a use to count half as much
RESULT_MAX = 300  # characters of the last result kept for lazy abbreviations


SEARCHES_FILE = STATE_DIR / "searches.json"
SEARCHES_KEPT = 100  # the searches of the window that Ctrl+Up brings back


class Searches:
    """What was typed in the window before choosing a result, the newest first: Ctrl+Up
    and Ctrl+Down bring it back. Only on this computer, in searches.json."""

    def __init__(self, path: Path | None = None, kept: int = SEARCHES_KEPT):
        self.path = path or SEARCHES_FILE
        self.kept = kept

    def load(self) -> list[str]:
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return []
        return [s for s in data if isinstance(s, str)] if isinstance(data, list) else []

    def add(self, text: str) -> None:
        text = text.strip()
        if not text:
            return
        # la más nueva arriba, sin repetirla
        items = [text] + [s for s in self.load() if s != text]
        try:
            atomic_write(self.path, json.dumps(items[:self.kept], ensure_ascii=False, indent=0))
        except OSError as e:
            print(f"cannot save the searches: {e}", file=sys.stderr)

    def matching(self, part: str) -> list[str]:
        """The searches that contain part (no case), but part itself; the newest first."""
        low = part.strip().lower()
        return [s for s in self.load() if low in s.lower() and s.strip() != part.strip()]


class Usage:
    """How often and how recently each abbreviation was used, for ranking."""

    # a query asks for every listed abbreviation: the file is looked at only once in so long
    RECHECK_S = 0.5

    def __init__(self, path: Path = USAGE_FILE):
        self.path, self.mtime, self.data = path, None, {}
        self.checked = -math.inf  # time.monotonic() of the last look at the file

    def load(self) -> dict:
        now = time.monotonic()
        if now - self.checked < self.RECHECK_S:
            return self.data
        self.checked = now
        try:
            mtime = self.path.stat().st_mtime
            if mtime != self.mtime:
                self.data, self.mtime = json.loads(self.path.read_text()), mtime
        except (OSError, ValueError):
            pass
        return self.data

    def record(self, key: str, result: str | None = None) -> None:
        """Count a use of key; result is kept to show next time (for lazy abbreviations)."""
        self.checked = -math.inf  # leído de nuevo: el otro proceso pudo contar uno
        entry = self.load().setdefault(key.lower(), {"count": 0, "last": 0})
        entry["count"] += 1
        entry["last"] = time.time()
        if result is not None:
            entry["result"] = result[:RESULT_MAX]
        try:
            # entero o nada: el servicio de KRunner y la ventana lo leen y lo escriben
            atomic_write(self.path, json.dumps(self.data, indent=1))
            self.mtime = self.path.stat().st_mtime
        except OSError as e:
            print(f"cannot save usage: {e}", file=sys.stderr)

    def last_result(self, key: str) -> str:
        return self.load().get(key.lower(), {}).get("result", "")

    def score(self, key: str) -> float:
        entry = self.load().get(key.lower())
        if not entry:
            return 0.0
        age = max(0.0, time.time() - entry["last"]) / 86400
        return entry["count"] * 0.5 ** (age / USAGE_HALF_LIFE)


class Added:
    """When each abbreviation appeared (for sorting the list of the settings dialog).

    The first time, the abbreviations that are there already get 0 (unknown): only the
    ones that come after have a date.
    """

    def __init__(self, path: Path | None = None):
        self.path = path or ADDED_FILE

    def load(self) -> dict[str, float] | None:
        try:
            return {str(k): float(v) for k, v in json.loads(self.path.read_text()).items()}
        except (OSError, ValueError, AttributeError):
            return None

    def note(self, keys) -> None:
        """Give today's date to the keys not seen before."""
        known = self.load()
        first = known is None
        known = known or {}
        now = time.time()
        new = {k.lower(): (0.0 if first else now) for k in keys if k.lower() not in known}
        if not new and not first:
            return
        known.update(new)
        try:
            atomic_write(self.path, json.dumps(known, indent=1))
        except OSError as e:
            print(f"cannot save the dates: {e}", file=sys.stderr)

    def when(self, key: str) -> float:
        return (self.load() or {}).get(key.lower(), 0.0)


BARE_KEY_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def toml_str(s: str) -> str:
    if "\n" in s and "'''" not in s and "\r" not in s:
        return "'''\n" + s + "'''"  # literal multi-line: no escaping needed
    return json.dumps(s, ensure_ascii=False)  # JSON strings are valid TOML basic strings


def toml_key(key: str) -> str:
    return key if BARE_KEY_RE.match(key) else json.dumps(key, ensure_ascii=False)


class Config:
    def __init__(self, path: Path):
        self.path = path
        self.mtime = None
        self.prefix = DEFAULT_PREFIX
        self.min_prefix_chars = 2
        self.cmd_timeout = CMD_TIMEOUT
        self.notify = True
        self.paste_keys: dict[str, str] = dict(TERMINAL_PASTE_KEYS)
        self.rank_by_use = True
        self.fuzzy = True  # names with the typed letters in order ("mcrns": macrons)
        self.restore_clipboard = True  # after pasting, the clipboard as it was
        self.erase_after_paste = False  # si se pega, ¿lo quita del historial?
        self.quick_phrase = False  # the fixed abbreviations also in fcitx5's Quick Phrase
        self.language = "auto"  # of the interface: "auto", "en" or "es"
        self.emoji_languages: list[str] = []  # más idiomas para buscar emojis, como "es"
        self.window = dict(WINDOW_DEFAULTS)  # [window], for the window without KRunner
        self.clipboard = dict(CLIPBOARD_DEFAULTS)  # [clipboard], py-abbr's history
        self.ai = dict(AI_DEFAULTS)  # [ai], cómo se le pregunta a Claude
        self.disabled_groups: list[str] = []
        self.abbrs: dict[str, dict] = {}  # by lowercase key; without disabled groups
        self.aliases: dict[str, str] = {}  # lowercase alias -> lowercase key
        self.disabled: dict[str, dict] = {}  # abbreviations in disabled groups
        self.error = ""

    def reload_if_changed(self) -> None:
        try:
            stat = self.path.stat()
        except FileNotFoundError:
            self.abbrs, self.error = {}, f"{self.path} not found"
            return
        # también el tamaño: dos escrituras en el mismo instante pueden tener la misma hora
        mtime = (stat.st_mtime_ns, stat.st_size)
        if mtime == self.mtime:
            return
        self.mtime = mtime
        try:
            data = tomllib.loads(self.path.read_text())
        except (OSError, tomllib.TOMLDecodeError) as e:
            self.error = f"config error: {e}"
            print(self.error, file=sys.stderr)
            return  # keep the last good config
        try:
            self.apply(data)
        except Exception as e:  # (no debería pasar: cada valor se revisa en apply)
            self.error = f"config error: {e}"
            print(self.error, file=sys.stderr)

    def apply(self, data: dict) -> None:
        """Take the settings and the abbreviations of data (the parsed file). A value of
        the wrong type falls back to its default, so the rest still loads."""
        # cada tabla debe ser una tabla: si no, como si no estuviera
        table = lambda name: data.get(name) if isinstance(data.get(name), dict) else {}  # noqa: E731
        settings = table("settings")
        self.prefix = setting(settings, "prefix", DEFAULT_PREFIX)
        self.min_prefix_chars = max(0, setting(settings, "min_prefix_chars", 2))
        self.cmd_timeout = setting(settings, "cmd_timeout", float(CMD_TIMEOUT))
        self.notify = setting(settings, "notify", True)
        self.paste_keys = dict(TERMINAL_PASTE_KEYS)
        self.paste_keys.update({app.lower(): str(keys).lower()
                                for app, keys in table("paste_keys").items()})
        self.rank_by_use = setting(settings, "rank_by_use", True)
        self.fuzzy = setting(settings, "fuzzy", True)
        self.restore_clipboard = setting(settings, "restore_clipboard", True)
        self.erase_after_paste = setting(settings, "erase_after_paste", False)
        self.quick_phrase = setting(settings, "quick_phrase", False)
        self.language = setting(settings, "language", "auto")
        set_language(self.language)  # the texts of this process follow it
        self.emoji_languages = [str(x).strip() for x in as_list(settings.get("emoji_languages"))
                                if str(x).strip()]
        self.window = window_settings(table("window"), settings)
        self.clipboard = clipboard_settings(table("clipboard"))
        self.ai = ai_settings(table("ai"))
        py_abbr_ai.SETTINGS.update(self.ai)  # el filtro ai() los lee de ahí
        self.disabled_groups = as_list(settings.get("disabled_groups"))
        off = {g.lower() for g in self.disabled_groups}
        abbrs, disabled = {}, {}
        for key, val in table("abbr").items():
            if isinstance(val, str):
                val = {"text": val}
            if isinstance(val, dict) and isinstance(val.get("ai"), str) and "text" not in val:
                val = {**val, "text": "{input}"}  # lo que va a Claude: lo escrito o el portapapeles
            if isinstance(val, dict) and isinstance(val.get("text"), str):
                target = disabled if str(val.get("group", "")).lower() in off else abbrs
                target[key.lower()] = {"key": key, **val}
        aliases = {}
        for key, abbr in abbrs.items():
            for alias in as_list(abbr.get("aliases")):
                if alias.lower() not in abbrs:  # a real name wins over an alias
                    aliases.setdefault(alias.lower(), key)
        self.abbrs, self.aliases, self.disabled, self.error = abbrs, aliases, disabled, ""
        # disabled groups can still be included with {abbr:key}; the dict is changed in
        # place without emptying it first, since lazy threads may be reading it now
        texts = {key: abbr["text"] for key, abbr in (disabled | abbrs).items()}
        ABBR_TEXTS.update(texts)
        for key in set(ABBR_TEXTS) - set(texts):
            ABBR_TEXTS.pop(key, None)

OLD_NAME = "krunner-abbr"  # el nombre del programa hasta la versión 3.0.0


def migrate_old_folders() -> list[str]:
    """Move ~/.config/krunner-abbr and ~/.local/state/krunner-abbr to their new names.

    Only once: when the new folder is not there yet. A link with the old name is left,
    pointing to the new folder, so a krunner-abbr 3 still installed somewhere keeps
    working. A link (e.g. into Dropbox) is moved as a link. Returns what was moved.
    """
    moved = []
    for new in (CONFIG_DIR, STATE_DIR):
        old = new.with_name(OLD_NAME)
        # una carpeta nueva vacía (la creó otro programa antes) no cuenta
        try:
            if new.is_dir() and not new.is_symlink() and not any(new.iterdir()) \
                    and (old.exists() or old.is_symlink()):
                new.rmdir()
        except OSError:
            pass
        # nada que mover, o ya se movió (la carpeta nueva existe)
        if not (old.exists() or old.is_symlink()) or new.exists() or new.is_symlink():
            continue
        if old.is_symlink() and old.resolve() == new.resolve():
            continue
        try:
            old.rename(new)
            old.symlink_to(new.name)
            moved.append(f"{old} -> {new}")
        except OSError as e:
            print(f"cannot move {old} to {new}: {e}", file=sys.stderr)
    for line in moved:
        print(f"moved {line}", file=sys.stderr)
    return moved


def ensure_config() -> None:
    """Create the configuration from the example on the first run, as install.py does
    (an RPM can't write into home folders). Never touches an existing file or symlink.
    Before, the folders of the old name (krunner-abbr) get the new one."""
    migrate_old_folders()
    if CONFIG_FILE.exists() or CONFIG_FILE.is_symlink():
        return
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with CONFIG_FILE.open("x") as f:
            f.write(EXAMPLE_CONFIG.read_text())
    except OSError as e:
        print(f"cannot create {CONFIG_FILE}: {e}", file=sys.stderr)
