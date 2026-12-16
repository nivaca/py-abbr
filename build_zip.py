#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Empaqueta py-abbr en un zip, para compartirlo o instalarlo con install.py.

El texto de --help, en inglés, está en HELP. Los archivos son los mismos del RPM
(build_rpm.source_files), en una carpeta py-abbr-VERSIÓN/ dentro del zip y con sus
permisos; el zip del lugar por omisión se copia también a dist/, en lugar de los
anteriores.
"""

import argparse
import zipfile
from pathlib import Path

from build_rpm import BUILD, HERE, NAME, keep_in_dist, source_files, version


def make_zip(ver: str, dest: Path) -> int:
    files = source_files()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            # from_file keeps the Unix permissions (the executable bit of the scripts)
            info = zipfile.ZipInfo.from_file(HERE / f, arcname=f"{NAME}-{ver}/{f}")
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, (HERE / f).read_bytes())
    return len(files)


# el texto de --help va en inglés, como la interfaz
HELP = """Bundle py-abbr in a zip file, to share it or install it with install.py.

    ./build_zip.py                      # build/py-abbr-VERSION.zip
    ./build_zip.py -o ~/py-abbr.zip

The files are the same as for the RPM (see build_rpm.py): the git working tree, also
the files not committed yet, but not the ignored ones. They go in a py-abbr-VERSION/
folder inside the zip, and keep their permissions, so ./install.py still runs after unzip.
The zip of the default place is copied to dist/ too, in place of the older ones.
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=HELP,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--output", type=Path, metavar="FILE",
                    help="where to write the zip (default build/py-abbr-VERSION.zip)")
    args = ap.parse_args()

    ver = version()
    dest = (args.output or BUILD / f"{NAME}-{ver}.zip").expanduser().resolve()
    count = make_zip(ver, dest)
    print(f"{NAME} {ver}: {count} files in {dest}")
    # Con -o el zip va adonde se pidió y no se copia a dist/.
    if args.output is None:
        print("Copied to dist/:", keep_in_dist(dest, f"{NAME}-*.zip").name)


if __name__ == "__main__":
    main()
