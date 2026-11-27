"""Тесты ядра: определение дистрибутива на подменённом os-release."""
from __future__ import annotations

import unittest
import tempfile
from pathlib import Path
from unittest import mock

from secadmin.core.config import ConfigManager, ConfigUpdater
from secadmin.core import distro
from secadmin.core.security import apply_password_policy, read_current_password_policy
from secadmin.core.backup import perform_backup
from secadmin.core.distro import DistroProfile

class TestDistroDetection(unittest.TestCase):
    def _detect_with(self, os_release_text: str):
        fake = mock.patch.object(
            distro, "_read_os_release",
            return_value=self._parse(os_release_text),
        )
        with fake:
            return distro.detect_profile()

    @staticmethod
    def _parse(text: str) -> dict:
        result = {}
        for line in text.splitlines():
            if "=" in line:
                k, _, v = line.partition("=")
                result[k.strip()] = v.strip().strip('"')
        return result

    def test_ubuntu(self):
        p = self._detect_with('ID=ubuntu\nID_LIKE=debian\n')
        self.assertEqual(p.family, "debian")

    def test_arch(self):
        p = self._detect_with('ID=arch\n')
        self.assertEqual(p.family, "arch")

    def test_manjaro_via_id_like(self):
        p = self._detect_with('ID=manjaro\nID_LIKE=arch\n')
        self.assertEqual(p.family, "arch")

    def test_unknown(self):
        p = self._detect_with('ID=gentoo\n')
        self.assertEqual(p.family, "unknown")

    def test_paths_exist_in_profiles(self):
        for profile in (distro.DEBIAN_PROFILE, distro.ARCH_PROFILE):
            self.assertIsInstance(profile.pwquality_conf, Path)


class TestConfigManager(unittest.TestCase):
    def test_dry_run_does_not_write(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "test.conf"
            p.write_text("old")
            cm = ConfigManager(dry_run=True)
            cm.write(p, "new")
            self.assertEqual(p.read_text(), "old")  # Не изменилось

    def test_write_creates_backup(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "test.conf"
            p.write_text("old")
            cm = ConfigManager(dry_run=False)
            self.assertTrue(cm.write(p, "new"))
            self.assertEqual(p.read_text(), "new")
            # Проверяем, что бэкап создан
            backups = list(Path(td).glob("test.conf.bak.*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(), "old")

class TestConfigUpdater(unittest.TestCase):
    def test_set_and_get(self):
        content = "# comment\nminlen = 8\n"
        cu = ConfigUpdater(content)
        self.assertEqual(cu.get_value("minlen"), "8")
        cu.set_value("minlen", "12")
        self.assertIn("minlen = 12", cu.to_string())
        self.assertNotIn("minlen = 8", cu.to_string())


class TestSecurity(unittest.TestCase):
    def test_apply_password_policy(self):
        with tempfile.TemporaryDirectory() as td:
            # Создаем фейковый профиль и конфиг
            conf = Path(td) / "pwquality.conf"
            conf.write_text("minlen = 8\n")
            
            profile = mock.Mock()
            profile.pwquality_conf = conf
            
            cm = ConfigManager(dry_run=False)
            apply_password_policy(profile, cm, minlen=12, minclass=4, maxrepeat=2)
            
            self.assertIn("minlen = 12", conf.read_text())
            self.assertIn("minclass = 4", conf.read_text())

class TestBackup(unittest.TestCase):
    def test_backup_dry_run(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src_dir"
            src.mkdir()
            dest = Path(td) / "dest_dir"
            dest.mkdir()
            
            profile = mock.Mock()
            profile.backup_tool = "tar" # Используем tar, чтобы не зависеть от rsync в тестах
            
            logs = []
            res = perform_backup(profile, src, dest, dry_run=True, logger=logs.append)
            
            self.assertTrue(res)
            self.assertTrue(any("tar" in log for log in logs))
            
                    
if __name__ == "__main__":
    unittest.main()