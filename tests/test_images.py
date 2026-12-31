"""Las imágenes del portapapeles: una de pocos KB puede decir 20000×20000 píxeles."""

import struct
import tempfile
import unittest
import zlib
from pathlib import Path

import support

import py_abbr_clipboard as clip


def png(width: int, height: int) -> bytes:
    """A PNG of one colour, 1 bit per pixel: tiny for any size."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    row = b"\x00" + b"\x00" * ((width + 7) // 8)
    raw = zlib.compress(row * height, 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 1, 0, 0, 0, 0))
            + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


class Stored(unittest.TestCase):
    def test_huge_pictures_are_not_kept(self):
        folder = Path(tempfile.mkdtemp(dir=support.WORK))
        history = clip.History(folder / "h.sqlite3", folder / "images")
        bomb = png(20000, 20000)
        self.assertLess(len(bomb), 200_000)  # pocos KB en el portapapeles
        self.assertIsNone(history.add_image(bomb, "image/png"))
        self.assertIsNotNone(history.add_image(png(64, 32), "image/png"))


@unittest.skipUnless(support.has_qt(), "no Qt binding")
class Drawn(unittest.TestCase):
    def setUp(self):
        from py_abbr_qt.QtWidgets import QApplication

        self.app = QApplication.instance() or QApplication([])
        self.folder = Path(tempfile.mkdtemp(dir=support.WORK))

    def test_scaled_on_reading(self):
        from py_abbr_icons import scaled_image

        path = self.folder / "big.png"
        path.write_bytes(png(20000, 20000))
        self.assertIsNone(scaled_image(str(path), 48))  # never decoded whole
        path = self.folder / "ok.png"
        path.write_bytes(png(1000, 500))
        image = scaled_image(str(path), 48)
        self.assertEqual((image.width(), image.height()), (48, 24))
        self.assertIsNone(scaled_image(str(self.folder / "none.png"), 48))


if __name__ == "__main__":
    unittest.main()
