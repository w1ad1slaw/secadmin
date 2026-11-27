"""Главное окно приложения."""
import tkinter as tk
from tkinter import ttk, messagebox
from secadmin.core.distro import detect_profile, check_tools
from secadmin.core.privileges import can_escalate, is_root

from secadmin.gui.widgets import LogConsole
from secadmin.gui.security_tab import SecurityTab
from secadmin.gui.backup_tab import BackupTab

class SecAdminApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SecAdmin - Административная панель")
        self.geometry("750x650")
        self.minsize(650, 550)

        # Улучшаем внешний вид
        style = ttk.Style(self)
        try:
            style.theme_use('clam') # Более современная и ровная тема
        except tk.TclError:
            pass
            
        style.configure("TLabel", font=("sans-serif", 10))
        style.configure("TButton", padding=5, font=("sans-serif", 10, "bold"))
        style.configure("Header.TLabel", font=("sans-serif", 11, "bold"))

        self.profile = detect_profile()
        
        self._build_ui()
        self._check_privileges()

    def _build_ui(self):
        # Верхняя панель с инфо о системе
        info_frame = ttk.Frame(self, padding=(15, 10))
        info_frame.pack(fill='x')
        
        ttk.Label(info_frame, text=f"Система: {self.profile.pretty_name} ({self.profile.family})", style="Header.TLabel").pack(side='left')
        
        tools = check_tools(self.profile)
        tool_text = "rsync: установлен" if tools['rsync'] else "rsync: НЕТ"
        ttk.Label(info_frame, text=f"Инструменты: {tool_text}", foreground="#666").pack(side='right')

        # Вкладки
        notebook = ttk.Notebook(self)
        notebook.pack(fill='both', expand=True, padx=15, pady=5)

        # Логгер
        def log_msg(msg):
            self.console.log(msg)

        # Создаем вкладки
        sec_tab = SecurityTab(notebook, self.profile, log_msg)
        bak_tab = BackupTab(notebook, self.profile, log_msg)

        notebook.add(sec_tab, text="  Безопасность  ")
        notebook.add(bak_tab, text="  Резервное копирование  ")

        # Консоль логов внизу
        ttk.Label(self, text="Журнал выполнения:", style="Header.TLabel").pack(anchor='w', padx=15, pady=(10, 0))
        self.console = LogConsole(self)
        self.console.pack(fill='both', expand=False, padx=15, pady=(5, 15))
        
        # Приветственный лог
        self.console.log("=== SecAdmin v0.1.0 ===")
        self.console.log("Приложение запущено. По умолчанию включен безопасный режим Dry-Run.")
        if not is_root():
            self.console.log("[Инфо] Вы работаете от обычного пользователя. Для записи в /etc потребуются права root (запрос пароля).")

    def _check_privileges(self):
        if not is_root() and not can_escalate():
            messagebox.showwarning(
                "Мало прав", 
                "Утилита не запущена от root и не найдено pkexec/sudo.\n"
                "Сохранение системных конфигов будет недоступно."
            )

if __name__ == "__main__":
    app = SecAdminApp()
    app.mainloop()