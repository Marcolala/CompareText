"""为 JSON / SQL / Java 三个格式类型生成 GUI 演示截图（自动格式化前后对比）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from comparetext.ui.mainwindow import MainWindow
from comparetext.ui.themes import apply_theme

CASES = {
    "json": (
        '{"project":"CompareText","version":1,"features":["diff","format"],"enabled":true}',
        '{"project":"CompareText","version":2,"features":["diff","format","export"],"enabled":false}',
    ),
    "sql": (
        "select u.id,u.name from users u where u.age>18 and u.active=1 order by u.id",
        "select u.id,u.name,u.email from users u where u.age>18 and u.active=0 order by u.id desc",
    ),
    "java": (
        'List<String> tags = Arrays.asList("a","b","c");\nMap<String,Integer> m = Map.of("x",1,"yy",22);',
        'List<String> tags = Arrays.asList("a","b","c","d");\nMap<String,Integer> m = Map.of("x",1,"yy",22,"zzz",333);',
    ),
}


def main() -> int:
    app = QApplication(sys.argv)
    apply_theme(app, "light")
    win = MainWindow()
    win.resize(1280, 720)
    win.show()

    outdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screenshots")
    os.makedirs(outdir, exist_ok=True)

    order = list(CASES.keys())

    def run_case(idx: int):
        if idx >= len(order):
            win.close()
            app.quit()
            return
        name = order[idx]
        left_raw, right_raw = CASES[name]
        win.left_pane.setPlainText(left_raw)
        win.right_pane.setPlainText(right_raw)
        win.left_title = f"{name} 原始（紧凑）"
        win.right_title = f"{name} 原始（紧凑）"
        win.left_title_label.setText(win.left_title)
        win.right_title_label.setText(win.right_title)
        # 选择格式并格式化两侧
        for side, combo in (("left", win.left_combo), ("right", win.right_combo)):
            combo.setCurrentIndex(combo.findData(name))
        win._format_side("left", silent=True)
        win._format_side("right", silent=True)
        win.left_title = f"{name} 格式化后"
        win.right_title = f"{name} 格式化后"
        win.left_title_label.setText(win.left_title)
        win.right_title_label.setText(win.right_title)
        win._recompute_diff()

        def grab():
            path = os.path.join(outdir, f"case_{name}.png")
            win.grab().save(path)
            print(f"saved {path}")
            QTimer.singleShot(300, lambda: run_case(idx + 1))

        QTimer.singleShot(700, grab)

    QTimer.singleShot(600, lambda: run_case(0))
    app.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main())
