# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""El icono de la bandeja del sistema y su menú.

El menú tiene las últimas entradas del historial, la pausa del historial, la
configuración, la ayuda y la salida; sync_tray lo muestra u oculta según la opción
tray_icon. Estaba dentro de py_abbr_window.py.
"""

from typing import TYPE_CHECKING

from py_abbr_qt.QtGui import QIcon
from py_abbr_qt.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from py_abbr_clipboard import describe
from py_abbr_filters import one_line
from py_abbr_i18n import tr
from py_abbr_icons import app_icon
from py_abbr_match import CLIP_ID, run_builtin
from py_abbr_widgets import key_label

if TYPE_CHECKING:  # solo para las anotaciones: importarla de verdad sería circular
    from py_abbr_window import Launcher

TRAY_RECENT = 10  # entries of the history in the tray menu


def sync_tray(window: Launcher) -> None:
    """Apply [window] again, and show or remove the tray icon as tray_icon says."""
    window.engine.cfg.reload_if_changed()
    window.apply_settings()
    wanted = (window.engine.cfg.window["tray_icon"] and not window.no_tray
              and QSystemTrayIcon.isSystemTrayAvailable())
    if wanted and window.tray is None:
        window.tray = make_tray(window)
    elif not wanted and window.tray is not None:
        window.tray.hide()
        window.tray.deleteLater()
        window.tray = None


def make_tray(window: Launcher) -> QSystemTrayIcon:
    """The tray icon with its menu."""
    cfg = window.engine.cfg
    tray = QSystemTrayIcon(app_icon())
    tray.setToolTip("py-abbr")
    menu = QMenu()
    tray.texts = []  # (action, English text), to translate them again
    for icon, text, slot in (
        ("edit-find", "Open", lambda: window.popup()),
        (None, None, None),
        ("configure", "Settings…", window.open_settings),
        ("help-hint", "First Steps…", window.welcome),
        ("help-contents", "Help", lambda: run_builtin(cfg, "help")),
        ("view-list-details", "py-abbr List", lambda: run_builtin(cfg, "list")),
        ("help-about", "About py-abbr", window.about),
        (None, None, None),
        ("media-playback-start", "Resume History", window.resume_history),
        (None, None, None),
        ("application-exit", "Quit", QApplication.quit),
    ):
        if text is None:
            menu.addSeparator()
            continue
        action = menu.addAction(QIcon.fromTheme(icon), tr(text))
        action.triggered.connect(lambda _=False, s=slot: s())
        if icon == "configure":  # su tecla cambia con la configuración
            tray.settings_action = action
            action.setText(tr(text) + "\t" + key_label(window.keys["key_settings"]))
        else:
            tray.texts.append((action, text))
        if icon == "media-playback-start":
            tray.resume_action = action
    # pausar el historial: un submenú, antes de “Reanudar”
    pause = QMenu(tr("Pause History"), menu)
    pause.setIcon(QIcon.fromTheme("media-playback-pause"))
    tray.texts.append((pause.menuAction(), "Pause History"))
    for text, minutes in (("For 5 Minutes", 5), ("For an Hour", 60),
                          ("Until I Resume It", 0)):
        action = pause.addAction(tr(text))
        action.triggered.connect(lambda _=False, m=minutes: window.pause_history(m))
        tray.texts.append((action, text))
    menu.insertMenu(tray.resume_action, pause)
    tray.pause_menu = pause  # (las pruebas lo miran)
    # las últimas copias: un clic copia otra vez
    recent = QMenu(tr("Recent Copies"), menu)
    recent.setIcon(QIcon.fromTheme("edit-paste"))
    tray.texts.append((recent.menuAction(), "Recent Copies"))
    menu.insertMenu(pause.menuAction(), recent)
    tray.recent_menu = recent  # (las pruebas lo miran)

    def update_history_entries():  # solo con el historial propio en marcha
        watching = window.clip_watcher is not None
        paused = watching and window.clip_watcher.paused()
        pause.menuAction().setVisible(watching and not paused)
        tray.resume_action.setVisible(paused)
        recent.clear()
        items = window.engine.history.items(limit=TRAY_RECENT) if watching else []
        for item in items:
            label = one_line(describe(item), 60).replace("&", "&&")  # & would be a key
            icon = "image-x-generic" if item["kind"] == "image" else (
                "pin" if item["pinned"] else "edit-paste")
            action = recent.addAction(QIcon.fromTheme(icon), label)
            action.triggered.connect(
                lambda _=False, i=item["id"]: window.engine.run(f"{CLIP_ID}h{i}"))
        recent.menuAction().setVisible(bool(items))
        window.show_paused()
    menu.aboutToShow.connect(update_history_entries)
    update_history_entries()
    tray.setContextMenu(menu)
    # un clic en el icono abre o cierra la ventana
    tray.activated.connect(lambda reason: window.toggle()
                           if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
    tray.menu = menu  # keep a reference: Qt does not own it
    tray.show()
    return tray
