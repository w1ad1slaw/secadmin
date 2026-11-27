"""Безопасная работа с текстовыми конфигами (чтение, запись, бэкап, dry-run)."""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Callable

from secadmin.core.distro import DistroProfile


class ConfigManager:
    def __init__(self, dry_run: bool = True, logger: Callable[[str], None] | None = None):
        # По умолчанию dry_run=True! Безопасность превыше всего.
        self.dry_run = dry_run
        self.log = logger or print

    def read(self, path: Path) -> str:
        """Читает файл. Если нет — возвращает пустую строку."""
        if not path.exists():
            self.log(f"[Config] Файл не найден: {path}. Считаем пустым.")
            return ""
        try:
            return path.read_text(encoding="utf-8")
        except PermissionError:
            self.log(f"[Config] ОШИБКА: Нет прав на чтение {path}. Запустите через sudo/pkexec.")
            raise
        except Exception as e:
            self.log(f"[Config] ОШИБКА чтения {path}: {e}")
            raise

    def write(self, path: Path, content: str) -> bool:
        """Записывает файл с предварительным бэкапом. Возвращает True при успехе."""
        # 1. Бэкап (даже в dry-run показываем, что сделали бы)
        backup_path = self._get_backup_path(path)
        if self.dry_run:
            self.log(f"[Dry-Run] Будет создан бэкап: {backup_path}")
            self.log(f"[Dry-Run] Будет записан файл: {path}")
            return True

        try:
            if path.exists():
                shutil.copy2(path, backup_path)
                self.log(f"[Config] Создан бэкап: {backup_path}")
            else:
                self.log(f"[Config] Файл {path} не существовал, бэкап не нужен.")

            # 2. Запись (атомарная, через временный файл)
            tmp_path = path.with_suffix(path.suffix + ".tmp")
            tmp_path.write_text(content, encoding="utf-8")
            tmp_path.replace(path)  # атомарный rename
            self.log(f"[Config] Успешно записан: {path}")
            return True
        except PermissionError:
            self.log(f"[Config] ОШИБКА: Нет прав на запись {path}. Нужен root.")
            return False
        except Exception as e:
            self.log(f"[Config] ОШИБКА записи {path}: {e}")
            return False

    def _get_backup_path(self, path: Path) -> Path:
        """Генерирует путь бэкапа: filename.bak.YYYYMMDD-HHMMSS"""
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        return path.with_name(f"{path.name}.bak.{ts}")


class ConfigUpdater:
    """Хелпер для редактирования конфигов в формате key = value (например, pwquality)."""

    def __init__(self, content: str):
        self.lines = content.splitlines()

    def set_value(self, key: str, value: str) -> None:
        """Обновляет ключ или добавляет его в конец."""
        key = key.strip()
        new_line = f"{key} = {value}"
        for i, line in enumerate(self.lines):
            stripped = line.strip()
            if stripped.startswith("#") or "=" not in stripped:
                continue
            if stripped.split("=")[0].strip() == key:
                self.lines[i] = new_line
                return
        self.lines.append(new_line)

    def get_value(self, key: str) -> str | None:
        """Возвращает текущее значение ключа (или None)."""
        key = key.strip()
        for line in self.lines:
            stripped = line.strip()
            if stripped.startswith("#") or "=" not in stripped:
                continue
            k, _, v = stripped.partition("=")
            if k.strip() == key:
                return v.strip()
        return None

    def to_string(self) -> str:
        return "\n".join(self.lines) + "\n"