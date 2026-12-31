# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Dónde corre py-abbr (RPM, código fuente, Flatpak o AppImage) y cómo llamar desde ahí a
los programas del sistema.

Dentro de Flatpak, wl-copy, ydotool, kdialog, xdg-open y los demás no están en el
sandbox: se corren en el sistema con `flatpak-spawn --host`. Fuera de Flatpak, host_cmd
devuelve la orden tal cual y which es shutil.which.
"""

import functools
import os
import re
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path

# /.flatpak-info solo existe dentro del sandbox
IN_FLATPAK = Path("/.flatpak-info").is_file()
FLATPAK_ID = os.environ.get("FLATPAK_ID", "io.github.nivaca.AbbrApp")
# las variables para el sistema (ABBR_ARG, ABBR_INPUT…) van en un archivo de aquí, no en
# la línea de comandos; la caché del sandbox (~/.var/app/ID/cache) tiene la misma ruta en
# el sistema
ENV_DIR = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "py-abbr" / "env"
# the host's shell reads the file, deletes it, then runs the command
SOURCE_AND_RUN = '. "$1"; rm -f -- "$1"; shift; exec "$@"'
def appimage_of(env, here: Path) -> str:
    """The AppImage this code runs from ('' if none). The runtime sets APPIMAGE (its
    path) and APPDIR (where it is mounted), and every child process inherits them: they
    count only if this file is inside APPDIR."""
    appimage, appdir = env.get("APPIMAGE", ""), env.get("APPDIR", "")
    if not appimage or not appdir:
        return ""
    return appimage if here.is_relative_to(appdir) else ""


# the runtime of an AppImage sets APPIMAGE to the file's path
APPIMAGE = appimage_of(os.environ, Path(os.path.abspath(__file__)))


def host_cmd(cmd: list[str], env: dict | None = None, watch: bool = False) -> list[str]:
    """cmd, to be run on the host: inside Flatpak, through flatpak-spawn --host.

    env is the environment the caller gives subprocess; only what differs from ours goes
    to the host (the host has its own). With watch, the host command ends with ours
    (a timeout kills flatpak-spawn, and so also what it started)."""
    if not IN_FLATPAK:
        return list(cmd)
    spawn = ["flatpak-spawn", "--host", *(["--watch-bus"] if watch else [])]
    # solo las variables nuevas o cambiadas (ABBR_ARG, ABBR_ASK1…)
    changed = {k: v for k, v in (env or {}).items() if os.environ.get(k) != v}
    if not changed:
        return [*spawn, *cmd]
    # not as --env=K=V: other users can read any command line in /proc, and these hold
    # the clipboard and the answers to prompts
    return [*spawn, "sh", "-c", SOURCE_AND_RUN, "sh", str(env_file(changed)), *cmd]


# lo que obliga a citar un argumento de Exec= (la especificación de los .desktop)
EXEC_RESERVED = frozenset(' \t\n"\'\\><~|&;$*?#()`')


def exec_arg(arg: str, desktop: bool = True) -> str:
    """arg for an Exec= line: quoted if it has to be, with \\ before " ` $ and \\ inside.
    desktop: for a .desktop file, which escapes \\ once more and % as %%; a D-Bus
    service file reads its Exec= without those two."""
    out = arg
    if not arg or EXEC_RESERVED & set(arg):
        out = '"' + re.sub(r'(["`$\\])', r"\\\1", arg) + '"'
    if desktop:
        out = out.replace("\\", "\\\\").replace("%", "%%")
    return out


def exec_line(args, desktop: bool = True) -> str:
    """The Exec= line that runs args, each one a single argument."""
    return " ".join(exec_arg(str(a), desktop) for a in args)


def env_file(variables: dict[str, str]) -> Path:
    """A file of 0600, in a folder of 0700, that exports variables for a POSIX shell."""
    ENV_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    ENV_DIR.chmod(0o700)
    lines = []
    for key, value in variables.items():
        if not re.fullmatch(r"[A-Za-z_]\w*", key):
            raise ValueError(f"not a variable name: {key!r}")
        lines.append(f"export {key}={shlex.quote(value)}\n")
    fd, path = tempfile.mkstemp(prefix="env-", dir=ENV_DIR)  # (mkstemp: 0600)
    with os.fdopen(fd, "w") as f:
        f.writelines(lines)
    return Path(path)


def shell_cmd(command: str, env: dict | None = None, watch: bool = True) -> list[str]:
    """A shell command line as a list, for subprocess without shell=True, on the host."""
    return host_cmd(["sh", "-c", command], env, watch)


@functools.cache
def _host_which(name: str) -> str | None:
    # command -v en el sistema; la respuesta se guarda mientras dure el proceso
    try:
        r = subprocess.run(["flatpak-spawn", "--host", "sh", "-c", 'command -v -- "$1"', "sh", name],
                           capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.strip() or None


def which(name: str) -> str | None:
    """Where the program name is on the host (shutil.which outside Flatpak)."""
    return _host_which(name) if IN_FLATPAK else shutil.which(name)


def self_command() -> list[str] | None:
    """The command that starts this installed program ("py-abbr"), for .desktop files and
    shortcuts; None when it runs from a folder of source code."""
    if IN_FLATPAK:
        return ["flatpak", "run", FLATPAK_ID]
    if APPIMAGE:
        return [APPIMAGE]
    return None
