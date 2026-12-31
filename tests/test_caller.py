"""Quién llama por D-Bus: solo KRunner (o Plasma, KWin) y el complemento de fcitx5."""

import unittest

import support  # noqa: F401

import py_abbr_caller as caller


class Bus:
    """A session bus that knows who owns which name, and the pid of each caller."""

    def __init__(self, owners: dict[str, str], pids: dict[str, int]):
        self.owners, self.pids = owners, pids

    def get_name_owner(self, name: str) -> str:
        if name not in self.owners:
            raise caller.DBusException(name)
        return self.owners[name]

    def get_unix_process_id(self, sender: str) -> int:
        return self.pids[sender]


class Callers(unittest.TestCase):
    def test_runner_hosts(self):
        bus = Bus({"org.kde.krunner": ":1.10", "org.kde.KWin": ":1.3"}, {})
        self.assertTrue(caller.owns_one_of(bus, ":1.10", caller.RUNNER_HOSTS))
        self.assertTrue(caller.owns_one_of(bus, ":1.3", caller.RUNNER_HOSTS))
        self.assertFalse(caller.owns_one_of(bus, ":1.99", caller.RUNNER_HOSTS))
        self.assertFalse(caller.owns_one_of(bus, "", caller.RUNNER_HOSTS))

    def test_called_from_a_program(self):
        # busctl (pid 30), started by fcitx5 (pid 20); an unrelated script (pid 40)
        procs = {30: ("busctl", 20), 20: ("fcitx5", 1), 40: ("python3", 2), 2: ("bash", 1)}
        bus = Bus({}, {":1.5": 30, ":1.6": 40})
        read = procs.get
        self.assertTrue(caller.started_by(bus, ":1.5", {"fcitx5"}, read=read))
        self.assertFalse(caller.started_by(bus, ":1.6", {"fcitx5"}, read=read))
        self.assertFalse(caller.started_by(bus, ":1.7", {"fcitx5"}, read=read))  # unknown

    def test_pause_minutes(self):
        self.assertEqual(caller.minutes(5), 5)
        for bad in (float("nan"), float("inf"), -1, 1e12):
            with self.subTest(bad), self.assertRaises(ValueError):
                caller.minutes(bad)


if __name__ == "__main__":
    unittest.main()
