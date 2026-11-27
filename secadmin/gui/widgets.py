"""Общие виджеты для GUI."""
import tkinter as tk
from tkinter import ttk, scrolledtext


class LogConsole(ttk.Frame):
    """Текстовое поле для вывода логов с авто-прокруткой."""
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.text = scrolledtext.ScrolledText(self, height=10, state='disabled', wrap='word')
        self.text.pack(fill='both', expand=True)

    def log(self, message: str) -> None:
        """Добавляет сообщение в консоль."""
        self.text.config(state='normal')
        self.text.insert('end', message + '\n')
        self.text.see('end')
        self.text.config(state='disabled')

    def clear(self) -> None:
        self.text.config(state='normal')
        self.text.delete('1.0', 'end')
        self.text.config(state='disabled')