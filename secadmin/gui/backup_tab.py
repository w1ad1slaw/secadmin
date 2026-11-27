"""Вкладка резервного копирования."""
import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path

from secadmin.core.backup import perform_backup
from secadmin.core.distro import DistroProfile

class BackupTab(ttk.Frame):
    def __init__(self, master, profile: DistroProfile, logger, **kwargs):
        super().__init__(master, **kwargs)
        self.profile = profile
        self.logger = logger
        self.dry_run_var = tk.BooleanVar(value=True)

        self._build_ui()

    def _build_ui(self):
        # Источник
        ttk.Label(self, text="Источник (что копируем):").pack(anchor='w', padx=10, pady=(10, 0))
        f_src = ttk.Frame(self)
        f_src.pack(fill='x', padx=10, pady=2)
        self.src_var = tk.StringVar(value="/etc")
        ttk.Entry(f_src, textvariable=self.src_var).pack(side='left', fill='x', expand=True)
        ttk.Button(f_src, text="Обзор...", command=lambda: self._browse_dir(self.src_var)).pack(side='right', padx=(5, 0))

        # Назначение
        ttk.Label(self, text="Назначение (куда копируем):").pack(anchor='w', padx=10, pady=(10, 0))
        f_dst = ttk.Frame(self)
        f_dst.pack(fill='x', padx=10, pady=2)
        self.dst_var = tk.StringVar(value=str(Path.home() / "backups"))
        ttk.Entry(f_dst, textvariable=self.dst_var).pack(side='left', fill='x', expand=True)
        ttk.Button(f_dst, text="Обзор...", command=lambda: self._browse_dir(self.dst_var)).pack(side='right', padx=(5, 0))

        # Управление
        frame_ctrl = ttk.Frame(self)
        frame_ctrl.pack(fill='x', padx=10, pady=15)

        ttk.Checkbutton(frame_ctrl, text="Режим проверки (Dry-Run)", variable=self.dry_run_var).pack(side='left')
        ttk.Button(frame_ctrl, text="Начать бэкап", command=self._apply).pack(side='right')

    def _browse_dir(self, var: tk.StringVar):
        path = filedialog.askdirectory()
        if path:
            var.set(path)

    def _apply(self):
        src = Path(self.src_var.get())
        dst = Path(self.dst_var.get())
        
        self.logger(f"--- Запуск бэкапа (Dry-Run={self.dry_run_var.get()}) ---")
        perform_backup(
            self.profile, 
            source=src, 
            dest=dst, 
            dry_run=self.dry_run_var.get(), 
            logger=self.logger
        )