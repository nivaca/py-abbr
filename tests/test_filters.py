# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Pruebas de los filtros (|upper, |title, |roman…) y de las cadenas de filtros."""

import unittest

import support
from py_abbr_filters import FILTERS, apply_filters, parse_filter_chain, preview

support.desktop("")  # nada toca el portapapeles de verdad


def run(chain: str, text: str) -> str:
    return apply_filters(text, parse_filter_chain(chain), 2.0)


class Filters(unittest.TestCase):
    def test_case(self):
        self.assertEqual(run("|upper", "the name"), "THE NAME")
        self.assertEqual(run("|title", "the name of the rose"), "The Name of the Rose")
        self.assertEqual(run("|titulo", "EL NOMBRE DE LA ROSA"), "El nombre de la rosa")
        self.assertEqual(run("|snake", "Hello World"), "hello_world")
        self.assertEqual(run("|camel", "hello big world"), "helloBigWorld")

    def test_calc_says_nothing_about_other_text(self):
        import warnings
        from py_abbr_filters import calc
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            with self.assertRaises(ValueError):
                calc("pkill -f '[p]y_abbr(_app)?\\.py'")  # a command on the clipboard
        self.assertEqual([str(w.message) for w in seen], [])

    def test_numbers_and_text(self):
        self.assertEqual(run("|roman", "2026"), "MMXXVI")
        self.assertEqual(run("|unroman", "MMXXVI"), "2026")
        self.assertEqual(run("|calc", "2*(3+4)"), "14")
        self.assertEqual(run("|utf16", r"é"), "é")
        self.assertEqual(run("|slug", "Hola Mundo!"), "hola-mundo")
        self.assertEqual(run("|unbase64", "aGk="), "hi")
        self.assertEqual(run("|datefmt(%d/%m/%Y)", "2026-10-28"), "28/10/2026")

    def test_chains_and_arguments(self):
        self.assertEqual(run("|upper|join", "a\nb"), "A B")
        self.assertEqual(run("|replace(o, 0)", "foo"), "f00")
        self.assertEqual(run("|sort", "b\na\nc"), "a\nb\nc")

    def test_bad_chains(self):
        with self.assertRaises(ValueError):
            parse_filter_chain("|nosuchfilter")
        with self.assertRaises(ValueError):
            parse_filter_chain("|quotes(es)")  # needs two styles

    def test_every_filter_has_a_description(self):
        for name, spec in FILTERS.items():
            self.assertTrue(callable(spec[0]), name)
            self.assertTrue(spec[3], name)

    def test_preview(self):
        self.assertEqual(preview("short"), ("short", False))
        title, multiline = preview("a <b>\nc")
        self.assertTrue(multiline)
        self.assertEqual(title, "a &lt;b&gt;<br>c")  # KRunner reads it as StyledText


if __name__ == "__main__":
    unittest.main()


class Untrusted(unittest.TestCase):
    """The clipboard can hold anything: no filter may take long on it, since filters run
    while the user types."""

    def quick(self, fn, *args, seconds: float = 1.0):
        import time

        start = time.monotonic()
        try:
            out = fn(*args)
        except ValueError as e:
            out = e
        self.assertLess(time.monotonic() - start, seconds, fn)
        return out

    def test_titulo_on_many_lines(self):
        titulo = FILTERS["titulo"][0]
        self.quick(titulo, "\n" * 40000)
        self.quick(titulo, " " * 40000)
        # it still capitalizes at the start of each line and after a full stop
        self.assertEqual(titulo("  el libro\nla casa. otra cosa"), "  El libro\nLa casa. Otra cosa")

    def test_calc_refuses_huge_numbers(self):
        calc = FILTERS["calc"][0]
        for expr in ("(((9**99)**99)**99)**99", "((9^99)^99)^99", "9**99*9**99*9**99" * 3):
            with self.subTest(expr):
                self.assertIsInstance(self.quick(calc, expr), ValueError)
        self.assertEqual(calc("2**10"), "1024")
        self.assertEqual(calc("(2**10)**3"), "1073741824")

    def test_markdown_in_linear_time(self):
        from py_abbr_filters import markdown_to_html

        for text in ("*a " * 40000, "_a " * 40000, "[" * 40000, "**a " * 20000):
            with self.subTest(text[:6]):
                self.quick(markdown_to_html, text)
        self.assertEqual(markdown_to_html("*it* **bold** [x](https://e.org)"),
                         '<p><i>it</i> <b>bold</b> <a href="https://e.org">x</a></p>')

    def test_markdown_links_only_to_the_web_and_mail(self):
        # {clipboard} in a Markdown abbreviation: a javascript: or file: link would be
        # pasted, as a link, into a word processor or a mail
        from py_abbr_filters import markdown_to_html

        for url in ("javascript:alert(1)", "file:///etc/passwd", "smb://h/s", "data:x"):
            with self.subTest(url):
                self.assertEqual(markdown_to_html(f"[x]({url})"), f"<p>[x]({url})</p>")
        for url in ("https://e.org", "http://e.org", "mailto:a@e.org", "#part", "page.html"):
            with self.subTest(url):
                self.assertIn(f'href="{url}"', markdown_to_html(f"[x]({url})"))
