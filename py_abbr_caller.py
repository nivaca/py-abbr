# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Quién llama a los servicios de D-Bus de py-abbr.

Cualquier programa de la sesión puede llamar a un servicio del bus. El de KRunner
(Match, Run) corre abreviaturas y devuelve el portapapeles y su historial, así que solo
responde a los procesos que alojan los buscadores: KRunner, Plasma y KWin, por los
nombres que tienen en el bus, que otro programa no puede tomar. Lo que fcitx5 pregunta
llega por busctl, un proceso que fcitx5 arranca: ahí se mira de qué programa viene.
"""

import math

try:
    import dbus

    DBusException = dbus.DBusException
except ImportError:  # (sin dbus-python: las pruebas sin escritorio)
    class DBusException(Exception):
        pass

# los que piden resultados de buscadores: KRunner, el lanzador y la vista general de
# Plasma, y la de KWin
RUNNER_HOSTS = ("org.kde.krunner", "org.kde.plasmashell", "org.kde.KWin")
PAUSE_MAX = 7 * 24 * 60  # minutes: a week at most
ANCESTORS = 4  # how far up the parents of a caller are looked at


def owns_one_of(bus, sender: str, names: tuple[str, ...]) -> bool:
    """Whether sender (a unique name, ":1.42") owns one of names on the bus."""
    if not sender:
        return False
    for name in names:
        try:
            if bus.get_name_owner(name) == sender:
                return True
        except DBusException:
            continue  # (nadie tiene ese nombre ahora)
    return False


def unix_pid(bus, sender: str) -> int | None:
    """The process id of sender, as the bus tells it."""
    try:
        if hasattr(bus, "get_unix_process_id"):
            return int(bus.get_unix_process_id(sender))
        return int(bus.call_blocking("org.freedesktop.DBus", "/org/freedesktop/DBus",
                                     "org.freedesktop.DBus", "GetConnectionUnixProcessID",
                                     "s", (sender,)))
    except (DBusException, KeyError, ValueError, TypeError):
        return None


def read_proc(pid: int) -> tuple[str, int] | None:
    """(name, parent's pid) of a process, from /proc; None if it is gone."""
    try:
        text = open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    # "pid (name) state ppid …": el nombre puede llevar espacios y paréntesis
    name = text[text.find("(") + 1:text.rfind(")")]
    fields = text[text.rfind(")") + 2:].split()
    try:
        return name, int(fields[1])
    except (IndexError, ValueError):
        return None


def started_by(bus, sender: str, programs: set[str], read=read_proc) -> bool:
    """Whether sender is one of programs, or was started by one (busctl by fcitx5)."""
    pid = unix_pid(bus, sender) if sender else None
    for _ in range(ANCESTORS):
        if not pid or pid <= 1:
            return False
        info = read(pid)
        if info is None:
            return False
        name, pid = info
        if name in programs:
            return True
    return False


def minutes(value: float) -> float:
    """A length of pause given over D-Bus, checked: finite, from 0 to a week."""
    value = float(value)
    if not math.isfinite(value) or not 0 <= value <= PAUSE_MAX:
        raise ValueError(f"a pause of {value} minutes")
    return value
