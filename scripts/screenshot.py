"""启动 GUI 并保存截图（浅色/深色），用于验证视觉效果。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from comparetext.ui.mainwindow import MainWindow
from comparetext.ui.themes import apply_theme


def main() -> int:
    app = QApplication(sys.argv)
    apply_theme(app, "light")
    win = MainWindow()
    win.resize(1360, 840)
    win.show()

    outdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screenshots")
    os.makedirs(outdir, exist_ok=True)

    def shot_light():
        QTimer.singleShot(300, lambda: _grab(win, os.path.join(outdir, "light.png"), "light"))
        QTimer.singleShot(1000, shot_dark)

    def shot_dark():
        win._toggle_theme()
        QTimer.singleShot(600, lambda: _grab(win, os.path.join(outdir, "dark.png"), "dark"))
        QTimer.singleShot(1200, finish)

    def finish():
        win.close()
        app.quit()

    def _grab(w, path, tag):
        pix = w.grab()
        pix.save(path)
        print(f"saved {path}")

    QTimer.singleShot(600, shot_light)
    app.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main())
