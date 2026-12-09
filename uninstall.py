#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Quita py-abbr para el usuario actual: los archivos que escribió install.py, y el runner
y la ventana que estén corriendo. La configuración se queda, salvo con --purge.

    ./uninstall.py [--purge]

(Es lo mismo que ./install.py --uninstall. Esta carpeta queda como está.)
"""

import argparse

import install


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=install.UNINSTALL_HELP)
    parser.add_argument("--purge", action="store_true",
                        help=f"remove also {install.CONF}")
    install.uninstall(parser.parse_args(argv).purge)


if __name__ == "__main__":
    main()
