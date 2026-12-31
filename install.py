#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Instala py-abbr para el usuario actual, desde esta carpeta (o con --uninstall, lo quita):

    ./install.py [--clean] [--replace-klipper | --keep-klipper]
    ./install.py --uninstall [--purge]          (lo mismo que ./uninstall.py [--purge])

Escribe en ~/.local/share (o XDG_DATA_HOME) el complemento de KRunner, el servicio de
D-Bus que lo arranca, la entrada del menú con su icono y el esquema de atajos; crea la
configuración desde el ejemplo solo si no hay ninguna. --clean la reemplaza por el
ejemplo y guarda una copia de la anterior. En Plasma pregunta si el historial del
portapapeles de py-abbr debe reemplazar a Klipper; --replace-klipper y --keep-klipper
responden sin preguntar.

La AppImage lo corre ("py-abbr.AppImage install") con su propio Python y con
PY_ABBR_COMMAND, su ruta, que entonces va en los archivos ("RUTA runner" para D-Bus,
"RUTA app" para la ventana) en lugar del Python y de esta carpeta.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if sys.version_info < (3, 14):
    sys.exit("py-abbr needs Python 3.14 or later")

# sin resolver los enlaces: la carpeta tal como se llamó (p. ej. un enlace en ~/dev)
HERE = Path(os.path.abspath(os.path.dirname(__file__)))
SERVICE = "io.github.nivaca.AbbrKRunner"
APP_ID = "io.github.nivaca.AbbrApp"

# una variable vacía cuenta como no puesta, como en el shell
for _name in ("XDG_DATA_HOME", "XDG_CONFIG_HOME"):
    if not os.environ.get(_name):
        os.environ.pop(_name, None)
DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
CONF = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "py-abbr"

# English, for --help
INSTALL_HELP = "Install py-abbr for the current user: KRunner, the application menu and the shortcuts."
UNINSTALL_HELP = "Remove py-abbr for the current user. Keeps your abbreviations unless --purge is given."

PLUGIN = """\
[Desktop Entry]
Name=py-abbr
Comment=Expand abbreviations and copy them to the clipboard
Icon=edit-paste
Type=Service
X-KDE-PluginInfo-Author=Nicolas Vaughan
X-KDE-PluginInfo-Name=krunner-abbr
X-KDE-PluginInfo-Version={version}
X-KDE-PluginInfo-License=GPL-3.0-or-later
X-KDE-PluginInfo-EnabledByDefault=true
X-Plasma-API=DBus2
X-Plasma-API-Minimum-Version=2.0
X-Plasma-DBusRunner-Service={service}
X-Plasma-DBusRunner-Path=/runner
X-Plasma-Runner-Min-Letter-Count=2
X-Plasma-Runner-Syntaxes=ex :q:,ex :q:|paste,ex |upper :q:,ex case :q:,ex clip :q:,ex settings,ex help
X-Plasma-Runner-Syntax-Descriptions=Expands the abbreviation :q: and copies the result. The keyword alone lists all abbreviations.,Expands :q: and pastes the result in the window where you were.,Applies filters (like |upper or |join) to :q: or to the clipboard.,Shows :q: (or the clipboard) in every case style.,Searches the clipboard history for :q:.,Opens the settings dialog.,Opens the reference: placeholders and filters and quote styles.
"""

DBUS_SERVICE = """\
[D-BUS Service]
Name={service}
Exec={exec}
"""

# the window without KRunner ("Abbreviations" in the application menu)
APP_ENTRY = """\
[Desktop Entry]
Type=Application
Name=py-abbr
GenericName=Abbreviation expander
Comment=Expand abbreviations and copy or paste them, without KRunner
Icon={app_id}
Exec={exec}
Terminal=false
Categories=Utility;TextTools;
Keywords=abbreviation;snippet;text;expand;clipboard;py-abbr;krunner-abbr;
"""


def paths(data: Path = DATA) -> dict[str, Path]:
    """Los archivos que escribe la instalación (y que borra la desinstalación)."""
    return {
        "plugin": data / "krunner" / "dbusplugins" / "krunner-abbr.desktop",
        "service": data / "dbus-1" / "services" / f"{SERVICE}.service",
        "menu": data / "applications" / f"{APP_ID}.desktop",
        "icon": data / "icons" / "hicolor" / "scalable" / "apps" / f"{APP_ID}.svg",
        "keys": data / "kcmkeys" / "py-abbr.kksrc",
    }


def commands(command: str | None) -> tuple[str, str, list[str]]:
    """What the files run: the runner (for the D-Bus service), the window (for .desktop
    files), both as Exec= lines, and the window as a list, to run it now. COMMAND is the
    AppImage, or None for this folder."""
    from py_abbr_host import exec_line  # (de esta carpeta)

    if command:
        # (sin argumentos la AppImage abre la ventana: "runner" es el servicio de KRunner)
        runner, app = [command, "runner"], [command, "app"]
    else:
        runner = ["/usr/bin/python3", f"{HERE}/py_abbr.py"]
        app = ["/usr/bin/python3", f"{HERE}/py_abbr_app.py"]
    # cada parte, un argumento: una carpeta con espacios, $ o % no se parte ni se expande
    return (exec_line(runner, desktop=False), exec_line(app),
            [command, "app"] if command else [sys.executable, str(HERE / "py_abbr_app.py")])


def unsafe_folder(path: Path) -> str | None:
    """Why D-Bus shouldn't run code from path (None if it may): it belongs to another
    user, or others can write in it."""
    st = path.stat()
    if st.st_uid != os.getuid():
        return "it belongs to another user"
    if st.st_mode & 0o022:
        return "others can write in it"
    return None


def version() -> str:
    text = (HERE / "py_abbr.py").read_text(encoding="utf-8")
    return re.search(r'^__version__ = "(.*)"', text, re.M).group(1)


def write_files(data: Path, runner_exec: str, app_exec: str) -> None:
    """El complemento, el servicio de D-Bus, la entrada del menú, el icono y los atajos."""
    files = paths(data)
    for path in files.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    files["plugin"].write_text(PLUGIN.format(version=version(), service=SERVICE),
                               encoding="utf-8")
    files["service"].write_text(DBUS_SERVICE.format(service=SERVICE, exec=runner_exec),
                                encoding="utf-8")
    files["menu"].write_text(APP_ENTRY.format(app_id=APP_ID, exec=app_exec), encoding="utf-8")
    shutil.copyfile(HERE / "packaging" / f"{APP_ID}.svg", files["icon"])
    # the shortcut scheme (System Settings, Shortcuts, Import lists it), with the commands
    # of this folder, since `py-abbr` is only on the PATH with the package
    scheme = (HERE / "packaging" / "py-abbr.kksrc").read_text(encoding="utf-8")
    files["keys"].write_text(re.sub(r"^Exec=py-abbr app", lambda _: f"Exec={app_exec}",
                                    scheme, flags=re.M), encoding="utf-8")


def make_config(conf: Path, clean: bool) -> None:
    """Crea la configuración desde el ejemplo, pero solo si no hay nada en esa ruta.

    Una configuración que ya existe no se toca nunca, salvo con --clean, y entonces se
    guarda antes una copia."""
    config = conf / "abbreviations.toml"
    example = (HERE / "abbreviations.toml").read_text(encoding="utf-8")
    conf.mkdir(parents=True, exist_ok=True)
    # exists() sigue los enlaces; is_symlink() ve también uno roto (p. ej. hacia una
    # carpeta de Dropbox que aún no se sincronizó)
    if clean and config.exists():
        backup = config.with_name(f"{config.name}.bak-{datetime.now():%Y%m%d-%H%M%S}")
        shutil.copyfile(config, backup)
        # through a symlink (e.g. into Dropbox) the file it points to is replaced
        config.write_text(example, encoding="utf-8")
        print(f"Replaced {config} with the example (your old one is in {backup})")
    elif clean and config.is_symlink():
        print(f"Kept {config}: it is a symlink to a file that is not there (not synced yet?)",
              file=sys.stderr)
    elif config.exists() or config.is_symlink():
        print(f"Kept your existing {config}")
    else:
        # "x": a second guard against overwriting
        with open(config, "x", encoding="utf-8") as f:
            f.write(example)
        print(f"Created {config} from the example")


def stop_running() -> None:
    """Detiene el runner y la ventana, para que el código nuevo tome efecto (D-Bus vuelve
    a arrancar el runner cuando haga falta) y reinicia KRunner."""
    # whatever folder they were started from (this one or a link to it, like ~/dev), also
    # with their names until 3.0.0 (python3.14 is the AppImage's Python)
    for pattern in (r"python3[.0-9]* .*[/](py|krunner)_abbr\.py$",
                    r"python3[.0-9]* .*[/](py|krunner)_abbr_app\.py( |$)"):
        subprocess.run(["pkill", "-f", pattern], check=False)
    subprocess.run(["kquitapp6", "krunner"], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def usage_hint() -> tuple[str, str]:
    """Los ejemplos del mensaje final, con la palabra clave configurada y las reglas del
    propio runner; si algo falla, los de siempre."""
    try:
        sys.path.insert(0, str(HERE))
        from py_abbr_config import CONFIG_FILE, DEFAULT_PREFIX, Config
        from py_abbr_match import SETTINGS_WORD

        cfg = Config(CONFIG_FILE)
        cfg.reload_if_changed()

        def with_trigger(trigger: str, word: str) -> str:
            return trigger + (" " if trigger[-1:].isalnum() else "") + word

        key = next(iter(cfg.abbrs.values()), {"key": "isod"})["key"]
        return (f"'{with_trigger(cfg.prefix, key)}'",
                f"'{with_trigger(cfg.prefix or DEFAULT_PREFIX, SETTINGS_WORD)}'")
    except Exception:
        return "'ex isod'", "'ex settings'"


def plasma_running() -> bool:
    return subprocess.run(["pgrep", "-x", "plasmashell"], check=False,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def install(clean: bool = False, klipper: str = "ask") -> None:
    command = os.environ.get("PY_ABBR_COMMAND")
    # D-Bus runs this code at each login: nobody else may change it
    for folder in [Path(command).parent] if command else [HERE, HERE / "py_abbr.py"]:
        reason = unsafe_folder(folder)
        if reason:
            sys.exit(f"Not installed: {folder}: {reason} (chmod go-w, or move it).")
    runner_exec, app_exec, app_run = commands(command)

    # las carpetas de krunner-abbr (su nombre hasta la 3.0.0) toman primero el nombre
    # nuevo, como hace el programa, para que la configuración de abajo sea la vieja
    sys.path.insert(0, str(HERE))
    import py_abbr_config
    py_abbr_config.migrate_old_folders()

    write_files(DATA, runner_exec, app_exec)
    make_config(CONF, clean)
    stop_running()
    example, settings = usage_hint()
    print(f"Installed. Open KRunner and type e.g. {example}, or {settings} to configure.")

    # Klipper: solo en Plasma, y preguntando (sin terminal, la respuesta es no)
    if klipper == "ask" and plasma_running():
        klipper = "keep"
        if sys.stdin.isatty():
            print()
            print("py-abbr can keep the clipboard history instead of Klipper: Klipper goes off in")
            print("the system tray, Meta+V opens py-abbr's history, and the window starts with the")
            print(f"session. (Undo it with: {app_exec} --use-klipper)")
            try:
                answer = input("Replace Klipper? [y/N] ")
            except EOFError:
                answer = ""
            if answer.strip().lower().startswith("y"):
                klipper = "replace"
    if klipper == "replace":
        done = subprocess.run([*app_run, "--replace-klipper"], check=False)
        if done.returncode:
            sys.exit(done.returncode)


def remove_files(data: Path) -> None:
    for path in paths(data).values():
        if path.exists() or path.is_symlink():
            path.unlink()
            print(f"Removed {path}")


def remove_config(conf: Path) -> None:
    """Borra la configuración (--purge)."""
    # un enlace (p. ej. hacia Dropbox) se quita, no lo que hay del otro lado
    if conf.is_symlink():
        conf.unlink()
    elif conf.is_dir():
        shutil.rmtree(conf)
    print(f"Removed {conf}")
    # the link with the name of before 4.0.0, if the move left one
    old = conf.parent / "krunner-abbr"
    if old.is_symlink():
        old.unlink()
        print(f"Removed {old}")


def uninstall(purge: bool = False) -> None:
    remove_files(DATA)
    if purge:
        remove_config(CONF)
    else:
        print(f"Kept {CONF} (run with --purge to delete it)")
    stop_running()
    print("Uninstalled.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=INSTALL_HELP)
    parser.add_argument("--clean", action="store_true",
                        help="replace your configuration with the example (a backup is kept)")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--replace-klipper", dest="klipper", action="store_const",
                        const="replace", default="ask",
                        help="let py-abbr's clipboard history replace Klipper, without asking")
    choice.add_argument("--keep-klipper", dest="klipper", action="store_const", const="keep",
                        help="keep Klipper, without asking")
    parser.add_argument("--uninstall", action="store_true",
                        help="remove py-abbr instead (the same as ./uninstall.py)")
    parser.add_argument("--purge", action="store_true",
                        help="with --uninstall: remove also your configuration")
    args = parser.parse_args(argv)
    if args.purge and not args.uninstall:
        parser.error("--purge goes with --uninstall")
    if args.uninstall:
        uninstall(args.purge)
    else:
        install(args.clean, args.klipper)


if __name__ == "__main__":
    main()
