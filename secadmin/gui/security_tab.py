"""Вкладка управления политиками безопасности."""
import tkinter as tk
from tkinter import ttk
from secadmin.core import security
from secadmin.core.config import ConfigManager
from secadmin.core.distro import DistroProfile

class SecurityTab(ttk.Frame):
    def __init__(self, master, profile: DistroProfile, logger, **kwargs):
        super().__init__(master, **kwargs)
        self.profile = profile
        self.logger = logger
        self.dry_run_var = tk.BooleanVar(value=True)  # По умолчанию безопасный режим

        self._build_ui()
        self._load_current()

    def _build_ui(self):
        # --- Парольная политика ---
        frame_pw = ttk.LabelFrame(self, text="Парольная политика (pwquality)")
        frame_pw.pack(fill='x', padx=10, pady=5)

        ttk.Label(frame_pw, text="Мин. длина:").grid(row=0, column=0, sticky='w', padx=5, pady=2)
        self.minlen_var = tk.IntVar(value=8)
        ttk.Spinbox(frame_pw, from_=4, to=64, textvariable=self.minlen_var, width=5).grid(row=0, column=1, sticky='w')

        ttk.Label(frame_pw, text="Классов символов:").grid(row=0, column=2, sticky='w', padx=15, pady=2)
        self.minclass_var = tk.IntVar(value=3)
        ttk.Spinbox(frame_pw, from_=1, to=4, textvariable=self.minclass_var, width=5).grid(row=0, column=3, sticky='w')

        # --- Faillock ---
        frame_lock = ttk.LabelFrame(self, text="Блокировка после неудачных входов (faillock)")
        frame_lock.pack(fill='x', padx=10, pady=5)

        ttk.Label(frame_lock, text="Попыток до блокировки:").grid(row=0, column=0, sticky='w', padx=5, pady=2)
        self.deny_var = tk.IntVar(value=3)
        ttk.Spinbox(frame_lock, from_=1, to=10, textvariable=self.deny_var, width=5).grid(row=0, column=1, sticky='w')

        ttk.Label(frame_lock, text="Время блокировки (сек):").grid(row=0, column=2, sticky='w', padx=15, pady=2)
        self.unlock_var = tk.IntVar(value=600)
        ttk.Spinbox(frame_lock, from_=60, to=86400, increment=60, textvariable=self.unlock_var, width=8).grid(row=0, column=3, sticky='w')

        # --- SSH ---
        frame_ssh = ttk.LabelFrame(self, text="Укрепление SSH")
        frame_ssh.pack(fill='x', padx=10, pady=5)

        self.disable_root_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame_ssh, text="Запретить вход root (PermitRootLogin no)", variable=self.disable_root_var).pack(anchor='w', padx=5, pady=2)
        self.disable_pw_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame_ssh, text="Запретить вход по паролю (PasswordAuthentication no)", variable=self.disable_pw_var).pack(anchor='w', padx=5, pady=2)

        # --- Управление ---
        frame_ctrl = ttk.Frame(self)
        frame_ctrl.pack(fill='x', padx=10, pady=15)

        ttk.Checkbutton(frame_ctrl, text="Режим проверки (Dry-Run)", variable=self.dry_run_var).pack(side='left')
        ttk.Button(frame_ctrl, text="Применить", command=self._apply).pack(side='right')

    def _load_current(self):
        """Читает текущие настройки при открытии."""
        cm = ConfigManager(dry_run=True, logger=lambda _: None) # тихий режим
        try:
            vals = security.read_current_password_policy(self.profile, cm)
            self.minlen_var.set(int(vals['minlen']))
            self.minclass_var.set(int(vals['minclass']))
        except Exception:
            pass # Если конфига нет или нет прав — оставляем дефолтные

    def _apply(self):
        cm = ConfigManager(dry_run=self.dry_run_var.get(), logger=self.logger)
        
        self.logger(f"--- Применение настроек безопасности (Dry-Run={cm.dry_run}) ---")
        
        security.apply_password_policy(
            self.profile, cm, 
            minlen=self.minlen_var.get(), 
            minclass=self.minclass_var.get(), 
            maxrepeat=3
        )
        security.apply_faillock_policy(
            self.profile, cm, 
            deny=self.deny_var.get(), 
            unlock_time=self.unlock_var.get()
        )
        security.apply_ssh_hardening(
            self.profile, cm, 
            disable_root=self.disable_root_var.get(), 
            disable_passwords=self.disable_pw_var.get()
        )