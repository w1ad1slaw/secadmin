"""Логика управления политиками безопасности (пароли, faillock, ssh)."""
from __future__ import annotations

from secadmin.core.config import ConfigManager, ConfigUpdater
from secadmin.core.distro import DistroProfile


def apply_password_policy(
    profile: DistroProfile, manager: ConfigManager, minlen: int, minclass: int, maxrepeat: int
) -> bool:
    """Обновляет /etc/security/pwquality.conf."""
    content = manager.read(profile.pwquality_conf)
    updater = ConfigUpdater(content)
    updater.set_value("minlen", str(minlen))
    updater.set_value("minclass", str(minclass))
    updater.set_value("maxrepeat", str(maxrepeat))
    return manager.write(profile.pwquality_conf, updater.to_string())


def apply_faillock_policy(
    profile: DistroProfile, manager: ConfigManager, deny: int, unlock_time: int
) -> bool:
    """Обновляет /etc/security/faillock.conf (блокировка после N неудач)."""
    if not profile.faillock_conf:
        manager.log("[Security] В этом дистрибутиве faillock не поддерживается.")
        return False

    content = manager.read(profile.faillock_conf)
    updater = ConfigUpdater(content)
    updater.set_value("deny", str(deny))
    updater.set_value("unlock_time", str(unlock_time))
    return manager.write(profile.faillock_conf, updater.to_string())


def apply_ssh_hardening(
    profile: DistroProfile, manager: ConfigManager, disable_root: bool, disable_passwords: bool
) -> bool:
    """Базовое укрепление SSH (отключение root и паролей)."""
    content = manager.read(profile.sshd_config)
    updater = ConfigUpdater(content)
    
    # В sshd_config ключи пишутся через пробел, но парсер ConfigUpdater
    # в основном ищет "=". Сделаем простую замену для SSH.
    # В идеале для SSH нужен свой парсер, но для MVP сойдет и замена по строкам.
    lines = content.splitlines()
    def set_ssh_key(key: str, value: str):
        new_line = f"{key} {value}"
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith("#") or not stripped:
                continue
            if stripped.split()[0].lower() == key.lower():
                lines[i] = new_line
                return
        lines.append(new_line)

    if disable_root:
        set_ssh_key("PermitRootLogin", "no")
    if disable_passwords:
        set_ssh_key("PasswordAuthentication", "no")

    return manager.write(profile.sshd_config, "\n".join(lines) + "\n")


def read_current_password_policy(profile: DistroProfile, manager: ConfigManager) -> dict:
    """Читает текущие настройки (для отображения в GUI)."""
    content = manager.read(profile.pwquality_conf)
    updater = ConfigUpdater(content)
    return {
        "minlen": updater.get_value("minlen") or "8",
        "minclass": updater.get_value("minclass") or "3",
        "maxrepeat": updater.get_value("maxrepeat") or "3",
    }