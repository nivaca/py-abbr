"""install.py y uninstall.py: los archivos que escriben y borran, con los comandos de la
carpeta o de la AppImage, y la configuración, que nunca se pisa sin --clean.

Nada de esto detiene el runner ni reinicia KRunner (stop_running no se llama aquí)."""

import configparser
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

import support
import install


class Work(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(dir=support.WORK))
        self.data = self.dir / "data"
        self.conf = self.dir / "config" / "py-abbr"
        self.out = io.StringIO()
        quiet = contextlib.ExitStack()
        quiet.enter_context(contextlib.redirect_stdout(self.out))
        quiet.enter_context(contextlib.redirect_stderr(self.out))
        self.addCleanup(quiet.close)

    def read(self, path):
        conf = configparser.ConfigParser(interpolation=None)
        conf.optionxform = str
        conf.read(path)
        return conf


class Files(Work):
    def test_from_the_folder(self):
        runner, app, run = install.commands(None)
        install.write_files(self.data, runner, app)
        files = install.paths(self.data)
        self.assertTrue(all(p.is_file() for p in files.values()))
        service = self.read(files["service"])["D-BUS Service"]
        self.assertEqual(service["Name"], install.SERVICE)
        self.assertEqual(service["Exec"], f"/usr/bin/python3 {install.HERE}/py_abbr.py")
        plugin = self.read(files["plugin"])["Desktop Entry"]
        self.assertEqual(plugin["X-Plasma-DBusRunner-Service"], install.SERVICE)
        self.assertEqual(plugin["X-KDE-PluginInfo-Version"], install.version())
        menu = self.read(files["menu"])["Desktop Entry"]
        self.assertEqual(menu["Exec"], f"/usr/bin/python3 {install.HERE}/py_abbr_app.py")
        self.assertEqual(run[-1], str(install.HERE / "py_abbr_app.py"))
        # the shortcut scheme runs this folder's window, with and without --clip
        keys = self.read(files["keys"])
        execs = sorted(keys[s]["Exec"] for s in keys.sections() if "Exec" in keys[s])
        self.assertEqual(execs, [app, app + " --clip"])
        self.assertEqual(files["icon"].read_bytes(),
                         (install.HERE / "packaging" / "io.github.nivaca.AbbrApp.svg").read_bytes())

    def test_from_the_appimage(self):
        image = "/home/me/My Apps/py-abbr-4.8.0-x86_64.AppImage"
        runner, app, run = install.commands(image)
        self.assertEqual(run, [image, "app"])
        install.write_files(self.data, runner, app)
        files = install.paths(self.data)
        self.assertEqual(self.read(files["service"])["D-BUS Service"]["Exec"], f'"{image}" runner')
        self.assertEqual(self.read(files["menu"])["Desktop Entry"]["Exec"], f'"{image}" app')
        self.assertIn(f'Exec="{image}" app --clip', files["keys"].read_text())

    def test_odd_paths_are_quoted(self):
        # a folder with spaces, a $ or a %: one argument each, as the specification of
        # .desktop files says (and D-Bus, which reads its own files without the \\ and %%)
        image = "/home/me/it's $HOME/50% off.AppImage"
        runner, app, run = install.commands(image)
        install.write_files(self.data, runner, app)
        files = install.paths(self.data)
        self.assertEqual(files["service"].read_text().split("Exec=")[1].splitlines()[0],
                         '"/home/me/it\'s \\$HOME/50% off.AppImage" runner')
        self.assertEqual(files["menu"].read_text().split("Exec=")[1].splitlines()[0],
                         '"/home/me/it\'s \\\\$HOME/50%% off.AppImage" app')
        old = install.HERE
        install.HERE = Path("/home/me/My Code/py-abbr")
        try:
            runner, app, _ = install.commands(None)
        finally:
            install.HERE = old
        self.assertEqual(runner, '/usr/bin/python3 "/home/me/My Code/py-abbr/py_abbr.py"')

    def test_a_folder_others_can_write_is_refused(self):
        # D-Bus would run what another user put in it
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            folder.chmod(0o755)
            self.assertIsNone(install.unsafe_folder(folder))
            folder.chmod(0o777)
            self.assertIn("others can write", install.unsafe_folder(folder))
            folder.chmod(0o755)

    def test_uninstall_removes_them(self):
        install.write_files(self.data, *install.commands(None)[:2])
        install.remove_files(self.data)
        self.assertFalse(any(p.exists() for p in install.paths(self.data).values()))
        install.remove_files(self.data)  # (nothing left: no error)


class Configuration(Work):
    def config(self):
        return self.conf / "abbreviations.toml"

    def test_created_once_then_kept(self):
        install.make_config(self.conf, clean=False)
        example = (install.HERE / "abbreviations.toml").read_text()
        self.assertEqual(self.config().read_text(), example)
        self.config().write_text("# mine\n")
        install.make_config(self.conf, clean=False)
        self.assertEqual(self.config().read_text(), "# mine\n")

    def test_clean_keeps_a_backup(self):
        self.conf.mkdir(parents=True)
        self.config().write_text("# mine\n")
        install.make_config(self.conf, clean=True)
        self.assertEqual(self.config().read_text(), (install.HERE / "abbreviations.toml").read_text())
        backups = list(self.conf.glob("abbreviations.toml.bak-*"))
        self.assertEqual([b.read_text() for b in backups], ["# mine\n"])

    def test_clean_through_a_link(self):
        # (como hacia Dropbox: se reemplaza el archivo del otro lado, el enlace queda)
        real = self.dir / "synced.toml"
        real.write_text("# mine\n")
        self.conf.mkdir(parents=True)
        self.config().symlink_to(real)
        install.make_config(self.conf, clean=True)
        self.assertTrue(self.config().is_symlink())
        self.assertIn("[", real.read_text())

    def test_broken_link_left_alone(self):
        self.conf.mkdir(parents=True)
        self.config().symlink_to(self.dir / "not-synced-yet.toml")
        for clean in (False, True):
            install.make_config(self.conf, clean=clean)
            self.assertTrue(self.config().is_symlink())
            self.assertFalse(self.config().exists())

    def test_purge(self):
        install.make_config(self.conf, clean=False)
        old = self.conf.parent / "krunner-abbr"
        old.symlink_to(self.conf)
        install.remove_config(self.conf)
        self.assertFalse(self.conf.exists())
        self.assertFalse(old.is_symlink())

    def test_purge_a_linked_folder(self):
        # the folder on the other side of the link stays
        real = self.dir / "synced"
        real.mkdir()
        (real / "abbreviations.toml").write_text("# mine\n")
        self.conf.parent.mkdir(parents=True)
        self.conf.symlink_to(real)
        install.remove_config(self.conf)
        self.assertFalse(os.path.lexists(self.conf))
        self.assertTrue((real / "abbreviations.toml").exists())


class Options(unittest.TestCase):
    def test_purge_needs_uninstall(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            install.main(["--purge"])

    def test_one_klipper_choice(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            install.main(["--replace-klipper", "--keep-klipper"])


if __name__ == "__main__":
    unittest.main()
