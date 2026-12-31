#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Hace la AppImage de py-abbr, para Linux:

    python3 tools/bundle-appimage.py [-o CARPETA] [--python APPIMAGE] [--appimagetool APPIMAGE]
                                     [--no-check]

El resultado es build/release/py-abbr-VERSIÓN-x86_64.AppImage (--output da otra carpeta).
Lleva un Python 3.14 propio (uno reubicable del proyecto python-appimage,
https://github.com/niess/python-appimage) con PyQt6, PyYAML, dbus-python y PyGObject
instalados, en las versiones de uv.lock. Corre en un Linux con glibc 2.39 y GLib 2.80 o
posteriores (Ubuntu 24.04, Debian 13, Fedora 40 y siguientes):

    py-abbr.AppImage app            la ventana (también sin argumentos)
    py-abbr.AppImage install        el complemento de KRunner, la entrada del menú y el
                                    atajo, que apuntan a la AppImage (install.py)
    py-abbr.AppImage uninstall      los quita (uninstall.py)
    py-abbr.AppImage settings       el diálogo de configuración
    py-abbr.AppImage runner         el servicio de KRunner (así lo arranca D-Bus)
    py-abbr.AppImage --list         lo demás va a py_abbr.py, como con el RPM

dbus-python y PyGObject no tienen ruedas en PyPI: se compilan en un contenedor de Ubuntu
24.04 (docker o podman), con el Python de la AppImage, y la AppImage lleva además
libgirepository-2.0 y los typelib de GLib de ese Ubuntu; la GLib, libdbus y lo demás son
los del sistema. PyQt6 trae su propio Qt; las bibliotecas de X11 que ese Qt pide y muchos
sistemas no tienen (libxcb-cursor y otras) van en opt/x11-libs, de Debian 10, y el
sitecustomize.py del Python carga cada una solo si el sistema no la tiene
(packaging/appimage/x11_libs.py).

Lo que necesita se descarga la primera vez y se guarda en ~/.cache/py-abbr-build: el
Python, appimagetool (https://github.com/AppImage/appimagetool), su runtime
(https://github.com/AppImage/type2-runtime) y las ruedas compiladas. Cada descarga tiene
su versión y su suma SHA-256 fijas aquí (PYTHON_APPIMAGE, APPIMAGETOOL, RUNTIME), y la
imagen de Ubuntu, su resumen: una que no coincida detiene la construcción.
Salvo con --no-check, al final corre las pruebas del programa con el Python de la AppImage
y la AppImage misma (--expand ex isod) con una carpeta personal vacía.
"""

import argparse
import hashlib
import io
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import urllib.request
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

if sys.version_info < (3, 14):
    sys.exit("py-abbr needs Python 3.14 or later.")

import build_rpm  # noqa: E402

APP_ID = "io.github.nivaca.AbbrApp"
ARCH = "x86_64"
RELEASE = ROOT / "build" / "release"
PYTHON = "3.14"


class Pinned(NamedTuple):
    """A file to download, with the SHA-256 it must have."""
    url: str
    sha256: str

    @property
    def name(self) -> str:
        return self.url.rsplit("/", 1)[1]


# Each with its version and sum (the ones GitHub gives for the release's files). To move
# to a newer one, change both: a "continuous" release changes under the same name
PYTHON_APPIMAGE = Pinned(
    "https://github.com/niess/python-appimage/releases/download/python3.14/"
    "python3.14.9-cp314-cp314-manylinux_2_28_x86_64.AppImage",
    "7ef9bb242394de8f4d5ad23cd2d2f1d44e9f894887ce095d11bc392cfa4b8c8f")
APPIMAGETOOL = Pinned(
    "https://github.com/AppImage/appimagetool/releases/download/1.9.1/"
    "appimagetool-x86_64.AppImage",
    "ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0")
# appimagetool bajaba el runtime "continuous" cada vez: este va con --runtime-file
RUNTIME = Pinned(
    "https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64",
    "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d")
# el sistema donde se compilan dbus-python y PyGObject: GLib 2.80, glibc 2.39 (cairo
# solo porque PyGObject compila pycairo para construirse, aunque luego no lo use); por su
# resumen, no por la etiqueta, que cambia con cada actualización de Ubuntu
BUILDER_IMAGE = ("docker.io/library/ubuntu:24.04@sha256:"
                 "541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09")
BUILDER_PACKAGES = ("build-essential", "pkg-config", "patchelf", "libdbus-1-dev", "libcairo2-dev",
                    "libglib2.0-dev", "libgirepository-2.0-dev", "gir1.2-glib-2.0")
# los typelib que usa py-abbr (GLib), con los que estos necesitan
TYPELIBS = ("GLib-2.0", "GLibUnix-2.0", "GObject-2.0", "GModule-2.0", "Gio-2.0", "GioUnix-2.0")

WHEELS = ("pyqt6", "pyqt6-qt6", "pyqt6-sip", "pyyaml")
SDISTS = ("dbus-python", "pygobject")

# Qt parts py-abbr does not use, left out to make the AppImage smaller
PRUNE_GLOBS = ["PyQt6/Qt6/qml", "PyQt6/Qt6/lib/libQt6Quick*", "PyQt6/Qt6/lib/libQt6Qml*",
               "PyQt6/Qt6/lib/libQt6Pdf*", "PyQt6/Qt6/lib/libQt6Designer*",
               "PyQt6/Qt6/lib/libQt6ShaderTools*", "PyQt6/Qt6/lib/libQt6Sensors*",
               "PyQt6/Qt6/lib/libQt6Multimedia*", "PyQt6/Qt6/lib/libQt6SpatialAudio*",
               "PyQt6/Qt6/lib/libQt6Bluetooth*", "PyQt6/Qt6/lib/libQt6Nfc*",
               "PyQt6/Qt6/lib/libQt6Positioning*", "PyQt6/Qt6/lib/libQt6WebChannel*",
               "PyQt6/Qt6/lib/libQt6Test*", "PyQt6/Qt6/lib/libQt6Help*",
               "PyQt6/Qt6/lib/libQt6RemoteObjects*", "PyQt6/Qt6/lib/libQt6SerialPort*",
               "PyQt6/Qt6/plugins/designer", "PyQt6/Qt6/plugins/qmltooling",
               "PyQt6/Qt6/plugins/multimedia", "PyQt6/Qt6/plugins/sensors",
               "PyQt6/Qt6/plugins/position", "PyQt6/Qt6/plugins/sqldrivers",
               "PyQt6/Qt6/plugins/renderers", "PyQt6/Qt6/plugins/assetimporters",
               "PyQt6/Qt6/plugins/scenegraph", "PyQt6/Qt6/plugins/qmllint",
               "PyQt6/Qt6/translations/designer_*", "PyQt6/Qt6/translations/linguist_*",
               "PyQt6/Qt6/translations/assistant_*", "PyQt6/Qt6/translations/qt_help_*",
               "PyQt6/Qt6/translations/qtmultimedia_*", "PyQt6/Qt6/translations/qtdeclarative_*",
               "PyQt6/Qt6/translations/qtwebengine_*", "PyQt6/Qt6/translations/qtserialport_*",
               "PyQt6/Qt6/translations/qtlocation_*", "PyQt6/Qt6/translations/qtconnectivity_*",
               "PyQt6/QtQuick*", "PyQt6/QtQml*", "PyQt6/QtPdf*", "PyQt6/QtDesigner*",
               "PyQt6/QtMultimedia*", "PyQt6/QtSensors*", "PyQt6/QtBluetooth*", "PyQt6/QtNfc*",
               "PyQt6/QtPositioning*", "PyQt6/QtWebChannel*", "PyQt6/QtTest*", "PyQt6/QtHelp*",
               "PyQt6/QtRemoteObjects*", "PyQt6/QtSerialPort*", "PyQt6/QtSpatialAudio*",
               "PyQt6/QtTextToSpeech*", "PyQt6/Qt6/lib/libQt6TextToSpeech*",
               "PyQt6/Qt6/plugins/texttospeech", "PyQt6/bindings", "PyQt6/uic", "PyQt6/lupdate",
               "PyQt6/*.pyi"]

# Las bibliotecas de X11 que Qt 6.5 y posteriores piden y muchos sistemas no traen
# (libxcb-cursor no está en un Ubuntu 24.04 recién instalado): de Debian 10, para glibc
# 2.28, con su suma SHA-256. Van en X11_FOLDER, y X11_HOOK, al final del sitecustomize.py
# del Python, carga cada una solo si el sistema no la tiene.
DEBIAN = "https://archive.debian.org/debian/"
X11_DEBS = (
    ("pool/main/x/xcb-util/libxcb-util0_0.3.8-3+b2_amd64.deb",
     "175287e26cf38c72c8bbdb3fb1ce8bbea6bd8d5663b6c1cd24795df09da68f5d"),
    ("pool/main/x/xcb-util/libxcb-util1_0.4.0-1+b1_amd64.deb",
     "4c48af51fb2ac1be0490067e7450aeda27bf6c6c395165de02199eee4835336f"),
    ("pool/main/x/xcb-util-renderutil/libxcb-render-util0_0.3.9-1+b1_amd64.deb",
     "be4b38a63e65c84e2f1322f044d05a9baa677e0f3dc68b742a0a109a3ff40ae9"),
    ("pool/main/x/xcb-util-image/libxcb-image0_0.4.0-1+b2_amd64.deb",
     "ba84ffa64521f1cb49d672f8fb6d8761097239500b17cd7ce591c952f0529ec3"),
    ("pool/main/x/xcb-util-cursor/libxcb-cursor0_0.1.1-4_amd64.deb",
     "bab731cd0143303f77461dd0a03ad20807bd3d767d5d6af6a11ff99c3b7aeac3"),
    ("pool/main/x/xcb-util-wm/libxcb-icccm4_0.4.1-1.1_amd64.deb",
     "f323194cb04cd4e5ae064fafec39db6dcf8a431cbd65a0bc53fa6c359862d8ff"),
    ("pool/main/x/xcb-util-keysyms/libxcb-keysyms1_0.4.0-1+b2_amd64.deb",
     "aed1436db9a3e63b10d00c4ed16248b5c82b5dd2963a83a761f406af65eb4b49"),
    ("pool/main/libx/libxcb/libxcb-xkb1_1.13.1-2_amd64.deb",
     "9e5d709c0644ec44b4d73a7fcb48f87e3d0885fc1adaeb419dc6cc2394934754"),
    # (libxkbcommon con su x11: van juntas, de la misma versión)
    ("pool/main/libx/libxkbcommon/libxkbcommon0_0.8.2-1_amd64.deb",
     "a93729f1d325598ad9c6a7ffe00c464fbe276181a3a124855041c1e303175f0c"),
    ("pool/main/libx/libxkbcommon/libxkbcommon-x11-0_0.8.2-1_amd64.deb",
     "ba870cd0d5960ca62afa72e41b43ef24aec0f48f33f3f48e64dda6109e150f61"),
)
X11_FOLDER = "opt/x11-libs"
X11_HOOK = ROOT / "packaging" / "appimage" / "x11_libs.py"

# lo que va del código en usr/share/py-abbr (install.py lee packaging/ y el ejemplo)
PROGRAM = ["py_abbr*.py", "py_abbr_fcitx.lua", "abbreviations.toml", "install.py",
           "uninstall.py", "LICENSE", "packaging/krunner-abbr.desktop",
           "packaging/io.github.nivaca.AbbrApp.desktop", "packaging/io.github.nivaca.AbbrApp.svg",
           "packaging/py-abbr.kksrc"]

# %(python)s: the interpreter, relative to the AppDir
APPRUN = r"""#!/bin/bash
#  py-abbr in an AppImage (made by tools/bundle-appimage.py)
ROOT="$(dirname "$(readlink -f -- "$0")")"
#  always this one: an APPDIR inherited from another AppImage is not ours
export APPDIR="$ROOT"
PYTHON="$APPDIR/%(python)s"
SHARE="$APPDIR/usr/share/py-abbr"
#  los typelib de GLib que lleva la AppImage (los de cada sistema están en otra carpeta)
export GI_TYPELIB_PATH="$APPDIR/usr/lib/girepository-1.0${GI_TYPELIB_PATH:+:$GI_TYPELIB_PATH}"
#  the X11 libraries that Qt needs, for systems without them (sitecustomize.py loads them)
[ -d "$APPDIR/%(x11)s" ] && export PY_ABBR_X11_LIBS="$APPDIR/%(x11)s"
#  -s: not the user's site-packages; -B: the AppImage cannot be written to (as flags, not
#  variables, so the programs py-abbr runs don't get them)
case "${1:-}" in
    "" ) exec "$PYTHON" -s -B "$SHARE/py_abbr_app.py" ;;
    app) shift; exec "$PYTHON" -s -B "$SHARE/py_abbr_app.py" "$@" ;;
    settings) exec "$PYTHON" -s -B "$SHARE/py_abbr_settings.py" ;;
    #  the KRunner service, as D-Bus starts it (install writes "runner" in its file)
    runner) shift; exec "$PYTHON" -s -B "$SHARE/py_abbr.py" "$@" ;;
    #  KRunner, the menu and the shortcut, with this file's path in them
    install) shift; PY_ABBR_COMMAND="${APPIMAGE:-$0}" \
                 exec "$PYTHON" -s -B "$SHARE/install.py" "$@" ;;
    uninstall) shift; exec "$PYTHON" -s -B "$SHARE/uninstall.py" "$@" ;;
esac
exec "$PYTHON" -s -B "$SHARE/py_abbr.py" "$@"
"""

# en el contenedor: los paquetes para compilar, luego las ruedas, con libgirepository
# junto a _gi (por RUNPATH) y los typelib en /out
BUILDER_SCRIPT = r"""set -euo pipefail
#  the files go back to the user also when something fails
trap 'chown -R %(owner)s /out' EXIT
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates %(packages)s >/dev/null
PY=$(ls /python/opt/python3*/bin/python3.* | grep -v config | head -1)
"$PY" -s -m pip wheel --no-deps --require-hashes --disable-pip-version-check -q \
    -r /out/sdists.txt -w /out/wheels \
    -Csetup-args=-Dpycairo=disabled -Csetup-args=-Dtests=false
mkdir -p /out/lib/girepository-1.0
cp -L /usr/lib/x86_64-linux-gnu/libgirepository-2.0.so.0 /out/lib/
for t in %(typelibs)s; do
    cp /usr/lib/x86_64-linux-gnu/girepository-1.0/$t.typelib /out/lib/girepository-1.0/
done
"""


def say(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def name(version: str) -> str:
    return f"{build_rpm.NAME}-{version}-{ARCH}.AppImage"


def cache_dir() -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    path = base / "py-abbr-build"
    path.mkdir(parents=True, exist_ok=True)
    return path


def fetch(url: str, path: Path) -> None:
    """Download url into path, over HTTPS only."""
    if not url.startswith("https://"):
        raise OSError(f"not an HTTPS address: {url}")
    say(f"Downloading {url} ...")
    tmp = path.with_name(path.name + ".tmp")
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    os.replace(tmp, path)


def sha256_of(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(url: str, path: Path, sha256: str | None = None) -> Path:
    """Download url into path (unless it is there already). With sha256, the file must
    have that sum: a cached copy that doesn't is fetched again, and a download that
    doesn't stops the build (it is deleted, never run)."""
    if path.is_file() and sha256 and sha256_of(path) != sha256:
        say(f"{path.name} in the cache is not the one pinned: downloading it again.")
        path.unlink()
    if not path.is_file():
        fetch(url, path)
    if sha256 and sha256_of(path) != sha256:
        path.unlink()
        raise OSError(f"{url} does not have the SHA-256 sum pinned ({sha256})")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def pinned(pin: Pinned) -> Path:
    """The file of pin, in the cache (by its sum: two versions never share a name)."""
    return download(pin.url, cache_dir() / f"{pin.sha256[:12]}-{pin.name}", pin.sha256)


# ---------------------------------------------------------------- uv.lock


def requirements(names) -> str:
    """Lines for pip with --require-hashes: name==version and every hash of uv.lock."""
    packages = {p["name"]: p for p in tomllib.loads((ROOT / "uv.lock").read_text())["package"]}
    lines = []
    for n in names:
        p = packages[n]
        hashes = [w["hash"] for w in p.get("wheels", [])]
        if "sdist" in p:
            hashes.append(p["sdist"]["hash"])
        lines.append(f"{n}=={p['version']} " + " ".join(f"--hash={h}" for h in hashes))
    return "\n".join(lines) + "\n"


def lock_key() -> str:
    """The versions of the compiled packages, to keep their wheels in the cache."""
    packages = {p["name"]: p for p in tomllib.loads((ROOT / "uv.lock").read_text())["package"]}
    return "-".join(f"{n}{packages[n]['version']}" for n in SDISTS)


# ---------------------------------------------------------------- compiled parts


def container_tool() -> str:
    for tool in ("podman", "docker"):
        if shutil.which(tool):
            return tool
    raise OSError("dbus-python and PyGObject are compiled in a container: install podman or "
                  "docker")


def container_owner(tool: str) -> str:
    """Who gets the files the container writes (chown): the user, as uid:gid. In podman
    without root the container's root is already the user, and uid:gid would be another
    of its mapped ids, so there it is 0:0."""
    if tool == "podman" and os.getuid() != 0:
        return "0:0"
    return f"{os.getuid()}:{os.getgid()}"


def compiled_parts(appdir: Path) -> Path:
    """The wheels of dbus-python and PyGObject, libgirepository and the typelibs, made in a
    container with the AppImage's Python; kept in the cache for the same versions."""
    out = cache_dir() / f"compiled-{PYTHON}-{lock_key()}"
    if (out / "lib" / "libgirepository-2.0.so.0").is_file() and len(list(out.glob("wheels/*.whl"))) == 2:
        say(f"Using the compiled dbus-python and PyGObject of {out}")
        return out
    shutil.rmtree(out, ignore_errors=True)
    (out / "wheels").mkdir(parents=True)
    (out / "sdists.txt").write_text(requirements(SDISTS))
    tool = container_tool()
    script = BUILDER_SCRIPT % {"packages": " ".join(BUILDER_PACKAGES),
                               "typelibs": " ".join(TYPELIBS),
                               "owner": container_owner(tool)}
    say(f"Compiling dbus-python and PyGObject in {BUILDER_IMAGE} ({tool}) ...")
    subprocess.run([tool, "run", "--rm", "-v", f"{appdir}:/python:ro,z", "-v", f"{out}:/out:z",
                    BUILDER_IMAGE, "bash", "-c", script], check=True)
    return out


# ---------------------------------------------------------------- the AppDir


SECRET_RE = re.compile(r"TOKEN|SECRET|PASSWORD|PASSWD", re.I)


def clean_env(**extra) -> dict:
    """The environment without what would make a Python look outside its own folders,
    and without tokens: the tests and the packages' code run in it."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("PYTHON", "PIP_", "VIRTUAL_ENV", "UV_", "CONDA"))
           and not SECRET_RE.search(k)}
    env.update(PYTHONNOUSERSITE="1", **extra)
    return env


def copy_parts(src: Path, dest: Path) -> None:
    """Copy the compiled libraries (written by the container) into dest, links as links:
    a link that leads out of src is refused (followed, it would put any file of this
    machine in the AppImage)."""
    top = src.resolve()
    for folder, dirs, names in os.walk(src):
        for n in dirs + names:
            p = Path(folder, n)
            if p.is_symlink() and not p.resolve().is_relative_to(top):
                raise OSError(f"{p} leads out of {src}: {os.readlink(p)}")
    shutil.copytree(src, dest, symlinks=True, dirs_exist_ok=True)


def bundled_python(appdir: Path) -> Path:
    found = [p for p in sorted(appdir.glob("opt/python3*/bin/python3.*"))
             if not p.name.endswith("-config")]
    if not found:
        raise OSError(f"there is no Python in {appdir}")
    return found[0]


def make_appdir(appdir: Path) -> None:
    """Turn the AppDir of the Python into that of py-abbr."""
    python = bundled_python(appdir)
    parts = compiled_parts(appdir)
    say(f"Installing PyQt6, PyYAML, dbus-python and PyGObject into {python.relative_to(appdir)} ...")
    with tempfile.TemporaryDirectory() as tmp:
        reqs = Path(tmp) / "wheels.txt"
        reqs.write_text(requirements(WHEELS))
        pip = [str(python), "-s", "-m", "pip", "install", "--isolated", "--no-cache-dir",
               "--no-warn-script-location", "--disable-pip-version-check", "--quiet", "--no-deps"]
        subprocess.run([*pip, "--only-binary", ":all:", "--require-hashes", "-r", str(reqs)],
                       check=True, env=clean_env())
        subprocess.run([*pip, *map(str, sorted(parts.glob("wheels/*.whl")))], check=True,
                       env=clean_env())
    site = next(appdir.glob("opt/python3*/lib/python3.*/site-packages"))
    for pattern in PRUNE_GLOBS:
        for path in site.glob(pattern):
            shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
    add_x11_libs(appdir, site)
    # libgirepository junto a _gi: su RUNPATH apunta a usr/lib de la AppDir
    lib = appdir / "usr" / "lib"
    copy_parts(parts / "lib", lib)
    for gi_so in (site / "gi").glob("_gi*.so"):
        rel = os.path.relpath(lib, gi_so.parent)
        set_runpath(gi_so, f"$ORIGIN/{rel}")
    # out with what makes it the Python's AppImage
    for pattern in ("AppRun", "*.desktop", "*.png", "*.svg", ".DirIcon", "usr/share/applications",
                    "usr/share/metainfo"):
        for path in appdir.glob(pattern):
            shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
    share = appdir / "usr" / "share" / "py-abbr"
    for pattern in PROGRAM:
        for src in ROOT.glob(pattern):
            dest = share / src.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
    apprun = appdir / "AppRun"
    apprun.write_text(APPRUN % {"python": python.relative_to(appdir), "x11": X11_FOLDER},
                      newline="\n")
    apprun.chmod(0o755)
    # the AppImage's own entry and icon (Exec is the AppImage itself)
    desktop = (ROOT / "packaging" / f"{APP_ID}.desktop").read_text()
    (appdir / f"{APP_ID}.desktop").write_text(desktop)
    shutil.copy2(ROOT / "packaging" / f"{APP_ID}.svg", appdir / f"{APP_ID}.svg")
    os.symlink(f"{APP_ID}.svg", appdir / ".DirIcon")
    icons = appdir / "usr" / "share" / "icons" / "hicolor" / "scalable" / "apps"
    icons.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "packaging" / f"{APP_ID}.svg", icons)


def deb_files(deb: bytes) -> dict[str, bytes]:
    """{path: contents} of the files and links (as b"link:TARGET") in the data of a Debian
    package."""
    if not deb.startswith(b"!<arch>\n"):
        raise OSError("not a Debian package")
    at, data = 8, None
    # un archivo ar: cabeceras de 60 bytes, y cada miembro empieza en un byte par
    while at + 60 <= len(deb):
        member = deb[at:at + 16].decode("ascii").strip().rstrip("/")
        size = int(deb[at + 48:at + 58].decode("ascii").strip())
        if member.startswith("data.tar"):
            data = deb[at + 60:at + 60 + size]
        at += 60 + size + size % 2
    if data is None:
        raise OSError("not a Debian package")
    out = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        for m in t.getmembers():
            path = m.name.lstrip("./")
            if m.issym():
                out[path] = b"link:" + m.linkname.encode()
            elif m.isfile():
                out[path] = t.extractfile(m).read()
    return out


def x11_libs(folder: Path) -> None:
    """The libraries of X11_DEBS in folder, each under its soname (libxcb-cursor.so.0), and
    the copyright notice of each package in folder/copyright/; downloaded if need be and
    checked against their sums."""
    folder.mkdir(parents=True, exist_ok=True)
    for path, sha256 in X11_DEBS:
        deb = download(DEBIAN + path, cache_dir() / path.rsplit("/", 1)[1])
        data = deb.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha256:
            deb.unlink()  # (que la próxima vez se baje otra vez)
            raise OSError(f"{deb} does not have the expected SHA-256 sum")
        files = deb_files(data)
        # su aviso de copyright y licencia, que debe ir con las copias
        package = path.rsplit("/", 1)[1].split("_")[0]
        notice = files.get(f"usr/share/doc/{package}/copyright")
        if notice is not None and not notice.startswith(b"link:"):
            (folder / "copyright").mkdir(exist_ok=True)
            (folder / "copyright" / package).write_bytes(notice)
        for member, contents in files.items():
            # el soname es un enlace (libxcb-cursor.so.0 -> libxcb-cursor.so.0.0.0): se
            # copia el archivo al que apunta, con ese nombre
            base = member.rsplit("/", 1)[-1]
            if not re.fullmatch(r"lib[\w+-]+\.so\.\d+", base):
                continue
            if contents.startswith(b"link:"):
                linked = os.path.normpath(os.path.join(os.path.dirname(member),
                                                       contents[5:].decode()))
                contents = files.get(linked)
            if contents is not None:
                (folder / base).write_bytes(contents)


def add_x11_libs(appdir: Path, site: Path) -> None:
    """The X11 libraries in X11_FOLDER of the AppDir, and the hook that loads them at the end
    of the sitecustomize.py of the Python (made if the Python has none)."""
    say("Adding the X11 libraries that Qt needs ...")
    x11_libs(appdir / X11_FOLDER)
    custom = site / "sitecustomize.py"
    old = custom.read_text().rstrip("\n") + "\n\n\n" if custom.is_file() else ""
    custom.write_text(old + X11_HOOK.read_text())


def set_runpath(path: Path, runpath: str) -> None:
    """Set the RUNPATH of a shared library with patchelf (on the host, or in the container)."""
    if shutil.which("patchelf"):
        subprocess.run(["patchelf", "--set-rpath", runpath, str(path)], check=True)
        return
    tool = container_tool()
    subprocess.run([tool, "run", "--rm", "-v", f"{path.parent}:/so:z", BUILDER_IMAGE, "bash", "-c",
                    "apt-get update -qq && apt-get install -y -qq patchelf >/dev/null && "
                    f"patchelf --set-rpath '{runpath}' /so/{path.name} && "
                    f"chown {container_owner(tool)} /so/{path.name}"], check=True)


def check_imports(appdir: Path) -> None:
    """Stop if the bundled Python can't import what py-abbr needs, on its own."""
    code = ("import dbus, dbus.mainloop.glib, yaml; from gi.repository import GLib; "
            "from PyQt6 import QtCore, QtGui, QtWidgets, QtSvg; "
            "print(dbus.__version__, GLib.glib_version, QtCore.PYQT_VERSION_STR)")
    env = clean_env(QT_QPA_PLATFORM="offscreen",
                    GI_TYPELIB_PATH=str(appdir / "usr" / "lib" / "girepository-1.0"))
    r = subprocess.run([str(bundled_python(appdir)), "-s", "-c", code], capture_output=True,
                       text=True, env=env)
    if r.returncode != 0:
        raise OSError(f"the bundled Python cannot import what py-abbr needs:\n{r.stderr.strip()}")
    say(f"Bundled dbus-python, GLib (of the system), PyQt6: {r.stdout.strip()}")


def run_tests(appdir: Path) -> None:
    """The program's tests, with the AppImage's Python and libraries."""
    say("Running the tests with the AppImage's Python ...")
    env = clean_env(GI_TYPELIB_PATH=str(appdir / "usr" / "lib" / "girepository-1.0"))
    subprocess.run([str(bundled_python(appdir)), "-s", "tools/test.py"], cwd=ROOT, check=True,
                   env=env)


def smoke_test(appimage: Path) -> None:
    """Run the AppImage as a user with nothing installed would: an empty home folder."""
    with tempfile.TemporaryDirectory() as home:
        env = clean_env(HOME=home, APPIMAGE_EXTRACT_AND_RUN="1")
        for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
            env.pop(var, None)
        r = subprocess.run([str(appimage), "--expand", "ex", "isod"], capture_output=True, text=True,
                           env=env, cwd=home)
    if r.returncode != 0 or "isod:" not in r.stdout:
        raise OSError(f"the AppImage failed (--expand ex isod):\n{(r.stderr or r.stdout).strip()}")
    say(f"The AppImage runs on its own (empty home folder): {r.stdout.strip().splitlines()[0]}")


def open_to_all(appdir: Path) -> None:
    """Let everyone read the AppDir: folders 0755, files 0644, or 0755 if they can be run."""
    for folder, dirs, names in os.walk(appdir):
        for n in dirs + names:
            p = Path(folder, n)
            if not p.is_symlink():
                p.chmod(0o755 if p.is_dir() or p.stat().st_mode & stat.S_IXUSR else 0o644)
    appdir.chmod(0o755)


def bundle(output: Path, python: Path | None, appimagetool: Path | None, check: bool) -> Path:
    python = python or pinned(PYTHON_APPIMAGE)
    appimagetool = appimagetool or pinned(APPIMAGETOOL)
    runtime = pinned(RUNTIME)
    path = output / name(build_rpm.version())
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run([str(python.resolve()), "--appimage-extract"], cwd=tmp, check=True,
                       stdout=subprocess.DEVNULL)
        appdir = tmp / "squashfs-root"
        make_appdir(appdir)
        check_imports(appdir)
        if check:
            run_tests(appdir)
        open_to_all(appdir)
        # (sin FUSE, como en un contenedor, la herramienta corre extraída)
        env = clean_env(ARCH=ARCH, APPIMAGE_EXTRACT_AND_RUN="1")
        tmp_out = path.with_name(path.name + ".tmp")
        subprocess.run([str(appimagetool.resolve()), "--no-appstream", "--comp", "zstd",
                        "--runtime-file", str(runtime), str(appdir), str(tmp_out)],
                       check=True, env=env, stdout=subprocess.DEVNULL)
    os.replace(tmp_out, path)
    smoke_test(path)
    return path


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="tools/bundle-appimage.py",
                                 description="Make py-abbr's AppImage, with a Python of its own.")
    ap.add_argument("-o", "--output", type=Path,
                    help="the folder to write it in (default: build/release/)")
    ap.add_argument("--python", type=Path, metavar="APPIMAGE",
                    help="the Python AppImage to use (default: one of python-appimage, downloaded)")
    ap.add_argument("--appimagetool", type=Path, metavar="APPIMAGE",
                    help="the appimagetool to use (default: downloaded)")
    ap.add_argument("--no-check", action="store_true",
                    help="without running the tests with the AppImage's Python")
    args = ap.parse_args(argv)
    # absoluta: la prueba del final corre la AppImage desde otra carpeta
    output = (args.output or RELEASE).resolve()
    output.mkdir(parents=True, exist_ok=True)
    try:
        path = bundle(output, args.python, args.appimagetool, not args.no_check)
    except (OSError, subprocess.CalledProcessError, KeyError, StopIteration) as e:
        sys.exit(f"bundle-appimage.py: {e}")
    print(f"Wrote {path} ({path.stat().st_size / 1e6:.1f} MB).")


if __name__ == "__main__":
    main()
