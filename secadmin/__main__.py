"""Точка входа в приложение."""
import sys
from secadmin.gui.app import SecAdminApp

def main() -> int:
    app = SecAdminApp()
    app.mainloop()
    return 0

if __name__ == "__main__":
    sys.exit(main())