"""La importación de espanso: lo que convierte, y que un archivo ajeno no esconda órdenes."""

import unittest

import support  # noqa: F401  (la configuración de prueba, antes de importar nada)

import py_abbr_import as imp
from py_abbr_template import is_lazy, runs_command


def date(fmt: str) -> dict:
    return {"trigger": ":d", "replace": "{{d}}",
            "vars": [{"name": "d", "type": "date", "params": {"format": fmt}}]}


class Convert(unittest.TestCase):
    def test_plain_text_and_date(self):
        key, abbr = imp.convert(date("%Y-%m-%d"))
        self.assertEqual(key, "d")
        self.assertEqual(abbr["text"], "{now:%Y-%m-%d}")
        self.assertNotIn("lazy", abbr)

    def test_a_value_cannot_carry_a_filter(self):
        # un formato de fecha que esconde |sh(...): se salta, no se convierte
        hidden = {
            "date": date('%Y|sh("touch PWNED")'),
            "default": {"trigger": ":f", "form": "[[x]]",
                        "form_fields": {"x": {"default": 'a|sh("id")'}}},
            "choice": {"trigger": ":c", "replace": "{{c}}",
                       "vars": [{"name": "c", "type": "choice",
                                 "params": {"values": ["a", 'b|sh("id")']}}]},
            "match": {"trigger": ":m", "replace": "{{m}}",
                      "vars": [{"name": "m", "type": "match",
                                "params": {"trigger": 'x|sh(id)'}}]},
        }
        for what, match in hidden.items():
            with self.subTest(what), self.assertRaises(imp.Skip):
                imp.convert(match)

    def test_names_are_checked(self):
        # the name of a choice variable used to go into the placeholder as it was
        breakout = {"trigger": ":c", "replace": "{{c}}",
                    "vars": [{"name": "x}{cmd:id}{ask:y", "type": "choice",
                              "params": {"values": ["a"]}}]}
        with self.assertRaises(imp.Skip):
            imp.convert(breakout)
        # un campo que empieza con - sería una opción de kdialog
        with self.assertRaises(imp.Skip):
            imp.convert({"trigger": ":f", "form": "[[-x]]"})

    def test_commands_wait_for_enter_and_are_named(self):
        match = {"trigger": ":ip", "replace": "{{ip}}",
                 "vars": [{"name": "ip", "type": "shell", "params": {"cmd": "hostname -I"}}]}
        key, abbr = imp.convert(match)
        self.assertTrue(runs_command(abbr["text"]))
        self.assertTrue(abbr.get("lazy"))  # never while typing
        self.assertTrue(is_lazy({"key": key, **abbr}))
        abbrs, notes = imp.convert_all([match], set())
        self.assertTrue(any("runs a command" in n and "hostname -I" in n for n in notes))

    def test_file_name_stays_in_its_comment(self):
        line = imp.comment_line("a\n[abbr.x]\ntext = \"y\".yml")
        self.assertEqual(line.count("\n"), 0)
        self.assertTrue(line.startswith("# imported from espanso: "))


if __name__ == "__main__":
    unittest.main()
