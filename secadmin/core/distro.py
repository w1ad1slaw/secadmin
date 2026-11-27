"""Определение дистрибутива Linux и связанных с ним путей/команд."""
from __future__ import annotations

import os
import platform
import shutil
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class DistroProfile:
    """Описание платформенных различий для одного семейства дистрибутивов."""
    family: str                       # "debian", "arch", "unknown"
    pretty_name: str                  # человекочитаемое имя
    pwquality_conf: Path              # конфиг парольной политики
    faillock_conf: Path | None        # конфиг блокировки после неудач
    sshd_config: Path
    backup_tool: str                  # "rsync" | "tar"
    service_manager: str              # "systemd" (пока только он)
    extra: dict = field(default_factory=dict)


# --- Профили для поддерживаемых семейств ---------------------------------

DEBIAN_PROFILE = DistroProfile(
    family="debian",
    pretty_name="Debian/Ubuntu",
    pwquality_conf=Path("/etc/security/pwquality.conf"),
    faillock_conf=Path("/etc/security/faillock.conf"),
    sshd_config=Path("/etc/ssh/sshd_config"),
    backup_tool="rsync",
    service_manager="systemd",
)

ARCH_PROFILE = DistroProfile(
    family="arch",
    pretty_name="Arch Linux",
    pwquality_conf=Path("/etc/security/pwquality.conf"),
    faillock_conf=Path("/etc/security/faillock.conf"),
    sshd_config=Path("/etc/ssh/sshd_config"),
    backup_tool="rsync",
    service_manager="systemd",
)

UNKNOWN_PROFILE = DistroProfile(
    family="unknown",
    pretty_name="Unknown Linux",
    pwquality_conf=Path("/etc/security/pwquality.conf"),
    faillock_conf=Path("/etc/security/faillock.conf"),
    sshd_config=Path("/etc/ssh/sshd_config"),
    backup_tool="tar",
    service_manager="systemd",
)

_PROFILES = {
    "debian": DEBIAN_PROFILE,
    "ubuntu": DEBIAN_PROFILE,
    "linuxmint": DEBIAN_PROFILE,
    "arch": ARCH_PROFILE,
    "manjaro": ARCH_PROFILE,
    "endeavouros": ARCH_PROFILE,
}


def _read_os_release() -> dict[str, str]:
    """Парсит /etc/os-release в словарь. Устойчив к отсутствию файла."""
    result: dict[str, str] = {}
    path = Path("/etc/os-release")
    if not path.is_file():
        return result
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        result[key.strip()] = value.strip().strip('"').strip("'")
    return result


def detect_profile() -> DistroProfile:
    """Возвращает профиль для текущего дистрибутива.

    Порядок: сначала /etc/os-release (ID и ID_LIKE), затем fallback
    на platform.system(). Если ничего не совпало — UNKNOWN_PROFILE.
    """
    if platform.system() != "Linux":
        # Утилита Linux-only, но пусть не падает на других ОС.
        return UNKNOWN_PROFILE

    info = _read_os_release()
    candidates: list[str] = []
    if info.get("ID"):
        candidates.append(info["ID"].lower())
    for like in info.get("ID_LIKE", "").lower().split():
        candidates.append(like)

    for name in candidates:
        if name in _PROFILES:
            return _PROFILES[name]

    return UNKNOWN_PROFILE


def require_tool(name: str) -> bool:
    """Есть ли команда в PATH (для проверки rsync/tar в бэкап-модуле)."""
    return shutil.which(name) is not None


def check_tools(profile: DistroProfile) -> dict[str, bool]:
    """Проверка доступности внешних утилит для выбранного профиля."""
    required = {"rsync": require_tool("rsync"), "tar": require_tool("tar")}
    return {
        "backup_tool_present": required.get(profile.backup_tool, False),
        "rsync": required["rsync"],
        "tar": required["tar"],
    }


def is_root() -> bool:
    return os.geteuid() == 0