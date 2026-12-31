# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Los dibujos de la ventana: el icono de la bandeja y los emojis como imágenes.

El icono se dibuja (no viene del tema) para poder ponerle el punto rojo mientras se
copia una contraseña; los emojis se pintan con la fuente que los tenga, para que se
vean igual en todas partes. Estaba dentro de py_abbr_window.py.
"""

from py_abbr_qt.QtCore import QPointF, QRectF, Qt
from py_abbr_qt.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QGuiApplication,
    QIcon,
    QImage,
    QImageReader,
    QPainter,
    QPalette,
    QPen,
    QPixmap,
)

from py_abbr_clipboard import IMAGE_MAX_PIXELS
from py_abbr_i18n import tr

GLYPH_PX = 64  # the side of the picture of an emoji, scaled down to the row


def draw_glyph(text: str, family: str = "") -> QPixmap | None:
    """text drawn as large as fits in a square; None if nothing was drawn (a Qt that
    cannot draw the colour emoji font, like the one of PyQt6 from pip)."""
    image = QImage(GLYPH_PX, GLYPH_PX, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    font = QFont(family) if family else QFont()
    font.setPixelSize(int(GLYPH_PX * 0.8))
    # más pequeño si no cabe a lo ancho (las dos letras de una bandera)
    width = QFontMetrics(font).horizontalAdvance(text)
    if width > GLYPH_PX:
        font.setPixelSize(max(8, int(font.pixelSize() * GLYPH_PX / width)))
    painter.setFont(font)
    painter.setPen(QGuiApplication.palette().color(QPalette.ColorRole.Text))
    painter.drawText(image.rect(), Qt.AlignmentFlag.AlignCenter, text)
    painter.end()
    # ¿algo dibujado? basta con mirar una cuadrícula de puntos
    step = 4
    for y in range(0, GLYPH_PX, step):
        for x in range(0, GLYPH_PX, step):
            if image.pixelColor(x, y).alpha():
                return QPixmap.fromImage(image)
    return None


def glyph_icon(text: str) -> QIcon:
    """An icon with an emoji drawn in it: in colour, or else in its text form (black
    and white, from a font such as Noto Emoji); an empty icon if neither can be drawn."""
    plain = "".join(ch for ch in text if ch != "\ufe0f")
    base = plain[:1]  # de una secuencia (👍🏽, 🏄‍♂️), el primero
    # una bandera son dos letras regionales: sin color, sus letras (🇨🇴 → CO)
    letters = "".join(chr(ord(ch) - 0x1F1E6 + ord("A")) for ch in plain
                      if 0x1F1E6 <= ord(ch) <= 0x1F1FF)
    candidates = [(text, ""), (plain + "\ufe0e", ""), (base + "\ufe0e", "")]
    if len(letters) == 2:  # antes que la forma de texto, que da una sola letra
        candidates.insert(1, (letters, ""))
    for candidate, family in candidates:
        pixmap = draw_glyph(candidate, family)
        if pixmap is not None:
            return QIcon(pixmap)
    return QIcon()


SECRET_DOT = QColor("#da4453")  # el rojo “negativo” de Breeze, para la marca de la contraseña


def glyph(size: int, color: QColor, secret: bool = False) -> QPixmap:
    """The icon of the app: a key with "ab" and three dots, what it expands to.

    It is drawn in color (the text color of the theme), like the monochrome icons of
    the tray, and not taken from the theme: edit-paste looked like a clipboard manager.
    With secret, a red dot in the lower right corner: a password is copied.
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    s = size / 22  # drawn on a grid of 22, the size of the tray icons
    painter.setPen(QPen(color, 1.6 * s))
    painter.drawRoundedRect(QRectF(1.5 * s, 2.5 * s, 19 * s, 17 * s), 3 * s, 3 * s)
    font = QFont()
    font.setBold(True)
    font.setPixelSize(max(6, round(9 * s)))
    painter.setFont(font)
    painter.drawText(QRectF(1.5 * s, 2.6 * s, 19 * s, 10.4 * s), Qt.AlignmentFlag.AlignCenter,
                     "ab")
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)
    for i in range(3):  # los tres puntos: lo que la abreviatura significa
        painter.drawEllipse(QPointF((7.5 + 3.5 * i) * s, 15.6 * s), s, s)
    if secret:
        # a hole first, so the dot stands apart from the frame it covers
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        painter.drawEllipse(QPointF(17 * s, 17 * s), 5.5 * s, 5.5 * s)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        painter.setBrush(SECRET_DOT)
        painter.drawEllipse(QPointF(17 * s, 17 * s), 4 * s, 4 * s)
    painter.end()
    return pixmap


def app_icon(secret: bool = False) -> QIcon:
    """The glyph at the usual sizes, in the current text color of the theme (with the
    red dot if secret)."""
    color = QGuiApplication.palette().color(QPalette.ColorRole.WindowText)
    icon = QIcon()
    for size in (16, 22, 24, 32, 48, 64):
        icon.addPixmap(glyph(size, color, secret))
    return icon


def secret_text(sources: set[str]) -> str:
    """What the tooltip of the tray says about a password copied ("" if none)."""
    if {"clipboard", "primary"} <= sources:
        return tr("The clipboard and the selection hold a password")
    if "clipboard" in sources:
        return tr("The clipboard holds a password")
    if "primary" in sources:
        return tr("The selection holds a password")
    return ""


def scaled_image(path: str, side: int) -> QImage | None:
    """The picture at path, at most side pixels wide and high, decoded at that size;
    None if it can't be read or has more than IMAGE_MAX_PIXELS (pictures on the
    clipboard come from anyone: never decoded whole)."""
    reader = QImageReader(path)
    size = reader.size()  # (de la cabecera, sin decodificar)
    if not size.isValid() or size.width() * size.height() > IMAGE_MAX_PIXELS:
        return None
    if side and max(size.width(), size.height()) > side:
        reader.setScaledSize(size.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio))
    image = reader.read()
    return None if image.isNull() else image
