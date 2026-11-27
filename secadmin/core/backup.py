"""Резервное копирование с помощью rsync или tar."""
from __future__ import annotations

import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from secadmin.core.distro import DistroProfile
from secadmin.core.privileges import escalate_command


def perform_backup(
    profile: DistroProfile,
    source: Path,
    dest: Path,
    dry_run: bool = True,
    logger=print
) -> bool:
    """Запускает процесс резервного копирования."""
    if not source.exists():
        logger(f"[Backup] ОШИБКА: Источник {source} не существует.")
        return False

    if not dest.parent.exists():
        logger(f"[Backup] ОШИБКА: Родительская папка назначения {dest.parent} не существует.")
        return False

    # Подготовка
    tool = profile.backup_tool
    if tool == "rsync" and not shutil.which("rsync"):
        logger("[Backup] rsync не найден, переключаемся на tar.")
        tool = "tar"

    # Создаем папку назначения, если нет
    if not dest.exists() and not dry_run:
        try:
            dest.mkdir(parents=True, exist_ok=True)
        except PermissionError:
            logger(f"[Backup] ОШИБКА: Нет прав на создание {dest}")
            return False

    if tool == "rsync":
        cmd = ["rsync", "-a", "--delete", str(source) + "/", str(dest)]
    else:
        # tar создает архивный файл
        archive_name = dest / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.tar.gz"
        cmd = ["tar", "-czf", str(archive_name), "-C", str(source.parent), source.name]
        dest = archive_name # для лога

    if dry_run:
        logger(f"[Dry-Run] Будет выполнено: {' '.join(escalate_command(cmd))}")
        return True

    logger(f"[Backup] Запуск: {' '.join(cmd)}")
    try:
        result = subprocess.run(escalate_command(cmd), capture_output=True, text=True)
        if result.returncode == 0:
            logger(f"[Backup] Успешно сохранено в {dest}")
            return True
        else:
            logger(f"[Backup] ОШИБКА: {result.stderr.strip()}")
            return False
    except Exception as e:
        logger(f"[Backup] ОШИБКА выполнения: {e}")
        return False