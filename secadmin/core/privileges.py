"""Вспомогательные функции для повышения прав (sudo/pkexec)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from secadmin.core.distro import is_root


def can_escalate() -> bool:
    """Проверяет, чем можно повысить права."""
    return is_root() or shutil.which("pkexec") is not None or shutil.which("sudo") is not None


def escalate_command(cmd: list[str]) -> list[str]:
    """Оборачивает команду в pkexec (для GUI) или sudo (fallback)."""
    if is_root():
        return cmd
    if shutil.which("pkexec"):
        return ["pkexec"] + cmd
    return ["sudo"] + cmd


def run_as_root(cmd: list[str], logger=print) -> bool:
    """Запускает команду с повышением прав. Возвращает True при коде возврата 0."""
    full_cmd = escalate_command(cmd)
    logger(f"[Privileges] Выполнение: {' '.join(full_cmd)}")
    try:
        result = subprocess.run(full_cmd, check=False)
        return result.returncode == 0
    except Exception as e:
        logger(f"[Privileges] Ошибка выполнения: {e}")
        return False


def write_file_as_root(path: Path, content: str, logger=print) -> bool:
    """Записывает файл от root, используя 'tee' (без создания временных файлов от юзера)."""
    if is_root():
        try:
            path.write_text(content, encoding="utf-8")
            return True
        except Exception as e:
            logger(f"[Privileges] Ошибка прямой записи: {e}")
            return False

    # Используем tee для записи в /etc через pkexec/sudo
    cmd = ["tee", str(path)]
    full_cmd = escalate_command(cmd)
    logger(f"[Privileges] Запись через: {' '.join(full_cmd)}")
    try:
        # Передаем content в stdin процесса
        result = subprocess.run(full_cmd, input=content, text=True, capture_output=True)
        if result.returncode != 0:
            logger(f"[Privileges] Ошибка: {result.stderr.strip()}")
            return False
        return True
    except Exception as e:
        logger(f"[Privileges] Ошибка: {e}")
        return False