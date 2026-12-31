# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Convierte los archivos de espanso (YAML) en abreviaturas de py-abbr.

    py_abbr.py --import-espanso base.yml            muestra el TOML
    py_abbr.py --import-espanso base.yml --write    lo añade a la configuración

Entiende los disparadores, replace / markdown / html, $|$ (el cursor), los
formularios y sus campos, y las variables echo, date (formato y desplazamiento),
clipboard, shell, script, choice, match y form. Lo que use otra cosa (disparadores
con expresiones regulares, imágenes, random, variables globales…) se salta, con una
nota en stderr, igual que los disparadores que ya existen.
"""

import re
import shlex
import shutil
import sys
from pathlib import Path

from py_abbr_config import Config, CONFIG_FILE, toml_key, toml_str
from py_abbr_template import runs_command

# un nombre de campo o de variable: letras, cifras, _ . -, y no empieza con - (kdialog
# lo leería como opción)
NAME_RE = re.compile(r"\w[\w.-]*")


class Skip(Exception):
    """This match can't be converted; the message says why."""


def literal(text: str) -> str:
    return text.replace("{", "{{").replace("}", "}}")


def key_for(trigger: str) -> str:
    """':date' -> 'date'; KRunner keys are one word."""
    key = re.sub(r"^\W+", "", trigger)
    # | también: dentro de {abbr:…} empezaría filtros (|sh…)
    if not key or re.search(r"[\s{}|]", key):
        raise Skip(f"trigger “{trigger}” can't be an abbreviation name")
    return key


def no_braces(text: str, what: str) -> str:
    """text, to go inside a placeholder: no braces, and no | either, which would start
    filters there (a date format '%Y|sh(…)' would run a command)."""
    if "{" in text or "}" in text:
        raise Skip(f"{what} contains {{ or }}, which placeholders can't hold")
    if "|" in text:
        raise Skip(f"{what} contains |, which would start filters in a placeholder")
    return text


def plain_name(text: str, what: str) -> str:
    """A field or variable name, as it goes inside a placeholder."""
    if not NAME_RE.fullmatch(text):
        raise Skip(f"{what} “{text}” is not a plain name")
    return text


def option_list(values: list) -> str:
    """Options for {choose}: a, b, "c, d"."""
    out = []
    for v in values:
        v = str(v["id"] if isinstance(v, dict) else v)
        no_braces(v, "a choice")
        out.append(f'"{v}"' if "," in v and '"' not in v else v)
    return ", ".join(out)


def field(name: str, spec: dict) -> str:
    """A form field as a prompt placeholder."""
    plain_name(name, "a form field name")
    spec = spec or {}
    if spec.get("type") in ("choice", "list"):
        return f"{{choose:{name}={option_list(spec.get('values', []))}}}"
    if spec.get("multiline"):
        return f"{{asktext:{name}}}"
    default = no_braces(str(spec.get("default", "")), "a default")
    return f"{{ask:{name}={default}}}" if default else f"{{ask:{name}}}"


def form_text(layout: str, fields: dict) -> str:
    """espanso form layout ([[field]]) as a template."""
    out, pos = [], 0
    for m in re.finditer(r"\[\[\s*([\w.-]+)\s*\]\]", layout):
        out += [literal(layout[pos:m.start()]), field(m[1], fields.get(m[1]))]
        pos = m.end()
    return "".join(out) + literal(layout[pos:])


def variable(var: dict) -> str | dict:
    """A variable's placeholder; a form variable gives {field: placeholder}."""
    kind, params = var.get("type"), var.get("params") or {}
    if kind == "echo":
        return literal(str(params.get("echo", "")))
    if kind == "date":
        fmt = no_braces(str(params.get("format", "%Y-%m-%d")), "a date format")
        offset = int(params.get("offset", 0))
        return f"{{now{f'{offset:+d}s' if offset else ''}:{fmt}}}"
    if kind == "clipboard":
        return "{clipboard}"
    if kind == "shell":
        return f"{{cmd:{no_braces(str(params.get('cmd', '')), 'the shell command')}}}"
    if kind == "script":
        return f"{{cmd:{no_braces(shlex.join(map(str, params.get('args', []))), 'the script')}}}"
    if kind == "choice":
        var_name = plain_name(str(var["name"]), "a variable name")
        return f"{{choose:{var_name}={option_list(params.get('values', []))}}}"
    if kind == "match":
        return f"{{abbr:{key_for(str(params.get('trigger', '')))}}}"
    if kind == "form":
        fields = params.get("fields", {})
        names = re.findall(r"\[\[\s*([\w.-]+)\s*\]\]", str(params.get("layout", "")))
        return {n: field(n, fields.get(n)) for n in names}
    raise Skip(f"variables of type “{kind}” aren't supported")


def convert(match: dict) -> tuple[str, dict]:
    """(key, abbreviation table) for one espanso match. Raises Skip."""
    triggers = match.get("triggers") or [match.get("trigger")]
    if not triggers or not triggers[0]:
        raise Skip("regex triggers aren't supported" if "regex" in match else "no trigger")
    key = key_for(str(triggers[0]))
    abbr = {}
    if "form" in match:
        text = form_text(str(match["form"]), match.get("form_fields", {}))
    else:
        for fmt in ("replace", "markdown", "html"):
            if fmt in match:
                body = str(match[fmt])
                if fmt != "replace":
                    abbr["format"] = fmt
                break
        else:
            raise Skip("images aren't supported" if "image_path" in match else "nothing to insert")
        values = {}
        for var in match.get("vars", []):
            values[var["name"]] = variable(var)

        def ref(m: re.Match) -> str:
            name, _, part = m[1].partition(".")
            if name not in values:
                raise Skip(f"unknown variable “{{{{{m[1]}}}}}” (global variables aren't imported)")
            value = values[name]
            if isinstance(value, dict):
                if part not in value:
                    raise Skip(f"unknown form field “{m[1]}”")
                return value[part]
            return value

        out, pos = [], 0
        for m in re.finditer(r"\{\{\s*([\w.-]+)\s*\}\}|\$\|\$", body):
            out.append(literal(body[pos:m.start()]))
            out.append("{cursor}" if m[0] == "$|$" else ref(m))
            pos = m.end()
        text = "".join(out) + literal(body[pos:])
    abbr["text"] = text
    abbr["description"] = str(match.get("label") or f"espanso {triggers[0]}")
    if runs_command(text):
        # una orden de un archivo ajeno corre solo con Enter, nunca al escribir
        abbr["lazy"] = True
    return key, abbr


def convert_all(matches: list, existing: set[str]) -> tuple[dict[str, dict], list[str]]:
    """The abbreviations of matches, and the notes: what was skipped, and what runs a
    command (to be read before adding them)."""
    abbrs, notes = {}, []
    for match in matches:
        trigger = match.get("trigger") or (match.get("triggers") or ["?"])[0]
        try:
            key, abbr = convert(match)
            if key.lower() in existing or key.lower() in {a.lower() for a in abbrs}:
                raise Skip(f"“{key}” already exists")
        except Skip as e:
            notes.append(f"skipped {trigger}: {e}")
            continue
        abbrs[key] = abbr
        if abbr.get("lazy"):
            notes.append(f"runs a command: {key}: {abbr['text']}")
    return abbrs, notes


def comment_line(file_name: str) -> str:
    """The comment before the imported abbreviations, always one line."""
    return "# imported from espanso: " + " ".join(file_name.split())


def to_toml(abbrs: dict[str, dict]) -> str:
    out = []
    for key, abbr in abbrs.items():
        out += ["", f"[abbr.{toml_key(key)}]"]
        out += [f"{name} = {toml_str(value)}" for name, value in abbr.items()]
    return "\n".join(out) + "\n"


def import_espanso(path: Path, existing: set[str]) -> tuple[dict[str, dict], list[str]]:
    """Converted abbreviations, and notes on what was skipped."""
    import yaml

    data = yaml.safe_load(path.read_text()) or {}
    abbrs, notes = convert_all(data.get("matches", []), existing)
    if data.get("global_vars"):
        notes.insert(0, "global_vars are not imported; matches using them are skipped")
    return abbrs, notes


def main(path: str, write: bool) -> None:
    cfg = Config(CONFIG_FILE)
    cfg.reload_if_changed()
    try:
        abbrs, notes = import_espanso(Path(path), set(cfg.abbrs))
    except ImportError:
        sys.exit("reading espanso files needs PyYAML: sudo dnf install python3-pyyaml")
    except Exception as e:  # OSError, yaml.YAMLError, unexpected structure
        sys.exit(f"cannot read {path}: {e}")
    for note in notes:
        print(note, file=sys.stderr)
    toml = to_toml(abbrs)
    if not write:
        print(toml, end="")
        return
    if not abbrs:
        sys.exit("nothing to import")
    shutil.copy2(CONFIG_FILE, CONFIG_FILE.with_name(CONFIG_FILE.name + ".bak"))
    with CONFIG_FILE.open("a") as f:
        f.write(f"\n{comment_line(Path(path).name)}{toml}")
    print(f"added {len(abbrs)} abbreviations to {CONFIG_FILE} "
          f"(previous version: {CONFIG_FILE.name}.bak)", file=sys.stderr)
