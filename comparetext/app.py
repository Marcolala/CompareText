"""应用入口：QApplication 装配。"""

from __future__ import annotations

import sys


def main() -> int:
    from PySide6.QtWidgets import QApplication

    from comparetext import APP_NAME
    from comparetext.ui.icon import make_app_icon
    from comparetext.ui.mainwindow import MainWindow
    from comparetext.ui.themes import apply_theme

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(make_app_icon())
    apply_theme(app, "light")

    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
