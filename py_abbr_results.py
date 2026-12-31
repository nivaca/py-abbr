# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""La lista de resultados de la ventana: cómo se pinta cada fila y cómo se arrastra.

Delegate dibuja cada resultado (icono, título, la línea de abajo, el número de
Alt+1…9, el encabezado del grupo) y ResultList deja arrastrar uno a otro programa.
Estaba dentro de py_abbr_window.py, que sigue teniendo la ventana (Launcher).
"""

import html
from typing import TYPE_CHECKING

from py_abbr_qt.QtCore import QMimeData, QRect, QSize, Qt, QUrl
from py_abbr_qt.QtGui import QFont, QFontMetrics, QIcon, QPalette, QPixmap
from py_abbr_qt.QtWidgets import (
    QApplication,
    QListWidget,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)

from py_abbr_desktop import OPEN_SCHEMES
from py_abbr_engine import Result
from py_abbr_filters import deaccent
from py_abbr_icons import glyph_icon, scaled_image

if TYPE_CHECKING:  # solo para las anotaciones: importarla de verdad sería circular
    from py_abbr_window import Launcher

NUMBERED = 9  # Alt+1 … Alt+9 copy the first nine results
DEFAULT_GROUP = "py-abbr"
# la línea que dice que nada coincide: Enter no hace nada con ella
EMPTY_ID = "\x1eempty"
ICON_CACHE_MAX = 300  # icons kept in memory; the oldest go first
ICON_SIDE = 128  # the pictures of the history, as icons: scaled, never whole
DRAG_SIDE = 4096  # and as what a drag carries


def plain_title(result: Result) -> str:
    """The title as plain text: for KRunner, long ones are a bit of HTML with <br>."""
    glyph = result.props.get("glyph")
    if glyph and result.title.startswith(glyph):  # el emoji ya es el icono: solo el nombre
        return result.title[len(glyph):].strip()
    if not result.props.get("multiline"):
        return result.title
    # las líneas van seguidas, separadas por ⏎
    return html.unescape(result.title.replace("<br>", " ⏎ "))


def details(result: Result, headed: bool = False) -> str:
    """The second line: the subtext, and the group when it is not the usual one (and
    no header above shows it already). For an abbreviation, only its name, why it
    matched and its description: what Enter does is said in the line of keys."""
    props = result.props
    group = props.get("category", "")
    if "name" in props:
        parts = [props.get("note", ""), props["name"], props.get("reason", ""),
                 props.get("about", "")]
    else:
        parts = [props.get("subtext", "")]
    return " · ".join(filter(None, [*parts, "" if headed or group == DEFAULT_GROUP else group]))


def row_height(font_height: int, density: str = "normal") -> int:
    """The height of a row: one line (compact) or two, with more room (roomy)."""
    if density == "compact":
        return font_height + 10
    return font_height * 2 + (24 if density == "roomy" else 14)


class Delegate(QStyledItemDelegate):
    """Each result: icon, title on the first line, smaller grey details below."""

    def __init__(self, launcher: Launcher):
        super().__init__(launcher.list)
        self.launcher = launcher
        self.icons: dict[str, QIcon] = {}  # QIcon.fromTheme busca en disco: una vez por nombre

    def icon(self, name: str, image: str = "", glyph: str = "") -> QIcon:
        """The icon of a result: a theme icon, the picture itself (the history), or a
        character drawn (an emoji)."""
        key = glyph or image or name
        if key not in self.icons:
            if len(self.icons) >= ICON_CACHE_MAX:  # pictures of the history are big
                self.icons.pop(next(iter(self.icons)))  # el más viejo primero
            icon = glyph_icon(glyph) if glyph else QIcon()
            if icon.isNull() and image:
                picture = scaled_image(image, ICON_SIDE)
                icon = QIcon(QPixmap.fromImage(picture)) if picture is not None else \
                    QIcon.fromTheme("image-x-generic")
            self.icons[key] = icon if not icon.isNull() else \
                QIcon.fromTheme(name, QIcon.fromTheme("edit-paste"))
        return self.icons[key]

    def header_height(self, option) -> int:
        return QFontMetrics(self.header_font(option.font)).height() + 8

    @staticmethod
    def header_font(font: QFont) -> QFont:
        small = QFont(font)
        small.setPointSizeF(max(6.0, font.pointSizeF() * 0.85))
        small.setBold(True)
        return small

    def sizeHint(self, option, index):
        height = row_height(option.fontMetrics.height(), self.launcher.window_cfg["density"])
        # la primera fila de cada grupo lleva encima su encabezado
        if index.row() in self.launcher.headers:
            height += self.header_height(option)
        # el ancho de la caja, no el de la ventana (que lleva también la sombra)
        return QSize(self.launcher.box.width() - 40, height)

    def paint_header(self, painter, option, text: str) -> int:
        """The name of a group above its first row; returns the height it takes."""
        height = self.header_height(option)
        painter.save()
        painter.setFont(self.header_font(option.font))
        painter.setPen(option.palette.color(QPalette.ColorRole.PlaceholderText))
        band = QRect(option.rect.left() + 8, option.rect.top() + 2,
                     option.rect.width() - 16, height - 4)
        painter.drawText(band, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom, text)
        painter.restore()
        return height

    @staticmethod
    def draw_marked(painter, rect, text: str, needle: str, font: QFont) -> None:
        """text, elided to rect, with the first occurrence of needle in bold."""
        metrics = QFontMetrics(font)
        text = metrics.elidedText(text, Qt.TextElideMode.ElideRight, rect.width())
        left = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        # se busca sin mayúsculas ni tildes, y se marca el mismo trozo del texto
        start = deaccent(text).lower().find(needle) if needle else -1
        if start < 0:
            painter.setFont(font)
            painter.drawText(rect, left, text)
            return
        bold = QFont(font)
        bold.setBold(True)
        x = rect.left()
        for part, part_font in ((text[:start], font), (text[start:start + len(needle)], bold),
                                (text[start + len(needle):], font)):
            painter.setFont(part_font)
            painter.drawText(QRect(x, rect.top(), rect.right() - x, rect.height()), left, part)
            x += QFontMetrics(part_font).horizontalAdvance(part)

    def paint(self, painter, option, index):
        result = self.launcher.result_at(index.row())
        if result is None:
            return super().paint(painter, option, index)
        header = self.launcher.headers.get(index.row())
        if header is not None:  # el encabezado arriba; la fila, debajo
            option = QStyleOptionViewItem(option)
            option.rect = option.rect.adjusted(0, self.paint_header(painter, option, header), 0, 0)
        widget = option.widget
        style = widget.style() if widget else QApplication.style()
        # el fondo (selección, hover) lo pinta el estilo
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.rect = option.rect  # sin la franja del encabezado
        opt.text, opt.icon = "", QIcon()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)

        look = self.launcher.window_cfg
        compact = look["density"] == "compact"
        pad = 8 if look["density"] == "roomy" else 4
        rect = option.rect.adjusted(8, pad, -8, -pad)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        palette = option.palette
        # el número de Alt+1 … Alt+9, a la izquierda (si se quiere)
        number_width = option.fontMetrics.horizontalAdvance("9") + 8 if look["numbers"] else 0
        if look["numbers"] and index.row() < NUMBERED and result.id != EMPTY_ID:
            painter.save()
            painter.setPen(palette.color(QPalette.ColorRole.HighlightedText if selected
                                         else QPalette.ColorRole.PlaceholderText))
            painter.drawText(QRect(rect.left(), rect.top(), number_width, rect.height()),
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                             str(index.row() + 1))
            painter.restore()
        rect = rect.adjusted(number_width, 0, 0, 0)
        text_rect = rect
        if look["icons"]:
            size = rect.height() - 4
            self.icon(result.icon, result.props.get("image", ""),
                      result.props.get("glyph", "")).paint(
                painter, QRect(rect.left(), rect.top() + 2, size, size))
            text_rect = rect.adjusted(size + 10, 0, 0, 0)
        needle = self.launcher.needle()
        title = plain_title(result)
        if result.props.get("kind") in ("prompt", "ai"):  # asks something first: "…"
            title += "…"
        if compact:  # una línea: el título, y los detalles en gris a su derecha
            room = QFontMetrics(option.font).horizontalAdvance(title + "    ")
            room = min(room, text_rect.width() * 3 // 5)
            top = text_rect.adjusted(0, 0, room - text_rect.width(), 0)
            bottom = text_rect.adjusted(room, 0, 0, 0)
        else:
            top = text_rect.adjusted(0, 0, 0, -text_rect.height() // 2)
            bottom = text_rect.adjusted(0, text_rect.height() // 2, 0, 0)

        painter.save()
        painter.setPen(palette.color(QPalette.ColorRole.HighlightedText if selected
                                     else QPalette.ColorRole.PlaceholderText
                                     if result.id == EMPTY_ID or result.props.get("pending")
                                     else QPalette.ColorRole.Text))
        self.draw_marked(painter, top, title, needle, QFont(option.font))
        small = QFont(option.font)
        small.setPointSizeF(max(6.0, option.font.pointSizeF() * 0.85))
        if not selected:  # gris, salvo sobre la selección
            painter.setPen(palette.color(QPalette.ColorRole.PlaceholderText))
        self.draw_marked(painter, bottom, details(result, bool(self.launcher.headers)),
                         needle, small)
        painter.restore()


def mime_of(payload: dict) -> QMimeData:
    """What a drag carries: plain text, and HTML, a link or a picture when there are."""
    mime = QMimeData()
    if payload.get("image"):  # un fichero de imagen: como fichero y como imagen
        mime.setUrls([QUrl.fromLocalFile(payload["image"])])
        picture = scaled_image(payload["image"], DRAG_SIDE)
        if picture is not None:  # (una demasiado grande va solo como fichero)
            mime.setImageData(picture)
        return mime
    mime.setText(payload["text"])
    if payload.get("html"):
        mime.setHtml(payload["html"])
    if payload.get("url"):
        url = QUrl.fromUserInput(payload["url"])
        # (como al abrirlo: solo la web, el correo y los archivos)
        if url.isValid() and url.scheme().lower() in OPEN_SCHEMES:
            mime.setUrls([url])
    return mime


class ResultList(QListWidget):
    """The list of results; a result can be dragged out to another program."""

    def __init__(self, launcher: Launcher):
        super().__init__()
        self.launcher = launcher
        self.setDragEnabled(True)
        self.setDragDropMode(QListWidget.DragDropMode.DragOnly)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        # Ctrl+clic y Mayús+clic eligen varias (en el historial se pegan juntas)
        self.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)

    def startDrag(self, actions) -> None:
        # Qt arrastraría el elemento vacío de la lista: se arrastra el resultado
        self.launcher.drag(self.currentRow())
