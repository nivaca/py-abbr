# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Pruebas de la expansión de plantillas: argumentos, portapapeles, preguntas, cursor."""

import unittest
from datetime import datetime

import support
from py_abbr_template import (CURSOR_MARK, ask_prompts, expand, needs_input, split_cursor,
                                   uses_arg)


class CursorMark(unittest.TestCase):
    def test_only_the_template_places_the_cursor(self):
        # the mark of {cursor} in a copied text (or a command's output) is dropped: it
        # would move the cursor somewhere, or ask for thousands of Left keys
        mark = CURSOR_MARK
        self.assertEqual(expand("{clipboard}", clipboard="a" + mark + "b", keep_cursor=True),
                         "ab")
        text = expand("x{cursor}y{clipboard}", clipboard=mark + "z", keep_cursor=True)
        self.assertEqual(split_cursor(text), ("xyz", 2))
        # an included abbreviation keeps its own {cursor}
        import py_abbr_template as t
        t.ABBR_TEXTS["inner"] = "<{cursor}>"
        self.addCleanup(t.ABBR_TEXTS.pop, "inner")
        self.assertEqual(split_cursor(expand("{abbr:inner}!", keep_cursor=True)), ("<>!", 2))

    def test_steps_back_have_a_limit(self):
        import py_abbr_desktop as desktop

        events = desktop.key_events("ctrl+v", 10**7)
        self.assertLessEqual(len(events), 4 + 2 * desktop.BACK_MAX)
        self.assertEqual(len(desktop.key_events("ctrl+v", 3)), 4 + 6)


class Expand(unittest.TestCase):
    def setUp(self):
        self.desk = support.desktop("hello world")
        support.config()  # fills the texts that {abbr:…} includes

    def test_what_runs_a_command(self):
        from py_abbr_template import runs_command

        self.assertTrue(runs_command("{cmd:date}"))
        self.assertTrue(runs_command("{clipboard|sh(sort -u)}"))  # a shell filter too
        self.assertFalse(runs_command("{clipboard|shuffle}"))
        self.assertFalse(runs_command("{date}"))

    def test_arguments(self):
        self.assertEqual(expand("{arg}", "x y"), "x y")
        self.assertEqual(expand("{arg1}-{arg2}", '"a b" c d'), "a b-c d")
        self.assertTrue(uses_arg("{arg}"))

    def test_input_is_typed_text_or_clipboard(self):
        self.assertEqual(expand("{input|upper}", "typed"), "TYPED")
        self.assertEqual(expand("{input|upper}"), "HELLO WORLD")

    def test_given_clipboard_is_not_read_again(self):
        self.assertEqual(expand("{clipboard} {clipboard}", clipboard="given"), "given given")
        self.assertEqual(self.desk.reads, 0)

    def test_dates_braces_and_includes(self):
        self.assertEqual(expand("{date:%Y}"), str(datetime.now().year))
        self.assertEqual(expand("{{x}}"), "{x}")
        self.assertEqual(expand("{abbr:sig}"), "Best,\nYour Name")

    def test_cursor(self):
        text = expand("\\emph{{{cursor}}}", keep_cursor=True)
        self.assertEqual(text, "\\emph{" + CURSOR_MARK + "}")
        self.assertEqual(split_cursor(text), ("\\emph{}", 1))

    def test_prompts(self):
        template = "{ask:Name=Bob} {ask:Name} {asktext:Msg} {choose:Pick=a, b} {askdate:When}"
        self.assertTrue(needs_input(template))
        self.assertFalse(needs_input("{date}"))
        self.assertEqual([p[:2] for p in ask_prompts(template)],
                         [("ask", "Name"), ("asktext", "Msg"), ("choose", "Pick"),
                          ("askdate", "When")])  # the same label only once
        with self.assertRaises(ValueError):
            expand("{ask:Name}")  # without answers: only when Enter is pressed
        answers = {("ask", "Name"): "Ann", ("asktext", "Msg"): "hi"}
        self.assertEqual(expand("{ask:Name} {asktext:Msg}", answers=answers), "Ann hi")


if __name__ == "__main__":
    unittest.main()
