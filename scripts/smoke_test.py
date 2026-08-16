"""无头冒烟测试：加载 UI、执行对比、模拟操作后自动退出。"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from comparetext.ui.mainwindow import MainWindow
from comparetext.ui.themes import apply_theme


def main() -> int:
    app = QApplication(sys.argv)
    apply_theme(app, "light")
    win = MainWindow()
    win.show()

    failures = []

    def check():
        try:
            # 对比已执行
            assert win.current_diff is not None
            s = win.current_diff.stats
            assert s["changed_blocks"] > 0, f"示例应有差异, got {s}"
            assert win.left_pane.line_number_area_width() > 0

            # 切换主题
            win._toggle_theme()
            assert win.theme_name == "dark"
            win._toggle_theme()
            assert win.theme_name == "light"

            # 修改文本触发重算
            win.left_pane.setPlainText('{"a":1}\n')
            win._recompute_diff()
            assert win.current_diff is not None

            # 格式化
            win.left_combo.setCurrentIndex(win.left_combo.findData("json"))
            win._format_side("left")
            assert '"a": 1' in win.left_pane.toPlainText()

            # 块复制
            win.right_pane.setPlainText('{"a": 99}\n')
            win._recompute_diff()
            from PySide6.QtGui import QTextCursor
            win.left_pane.moveCursor(QTextCursor.MoveOperation.Start)
            win._copy_block("left", "right")
            assert '"a": 1' in win.right_pane.toPlainText(), win.right_pane.toPlainText()

            # 导出
            from comparetext.export import export_html, export_markdown
            html = export_html(win.current_diff, "L", "R", "dark")
            md = export_markdown(win.current_diff, "L", "R")
            assert "<table" in html and "```diff" in md

            print("SMOKE OK")
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            failures.append(str(exc))
        finally:
            win.close()
            app.quit()

    QTimer.singleShot(600, check)
    app.exec()
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
