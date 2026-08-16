"""像素级验证：渲染后检查差异高亮颜色是否真的出现在画布上。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from comparetext.ui.mainwindow import MainWindow
from comparetext.ui.themes import apply_theme, get_theme

_ORIGINAL_LEFT = 'first line\ncommon line\n{"version": 1}\n'
_ORIGINAL_RIGHT = 'first line\ncommon line!\n{"version": 2}\n'


def has_color(img: QImage, rgb) -> bool:
    for y in range(0, img.height(), 2):
        for x in range(0, img.width(), 2):
            c = img.pixelColor(x, y)
            if abs(c.red() - rgb[0]) < 12 and abs(c.green() - rgb[1]) < 12 and abs(c.blue() - rgb[2]) < 12:
                return True
    return False


def main() -> int:
    app = QApplication(sys.argv)
    theme = apply_theme(app, "light")
    win = MainWindow()
    win.resize(1200, 700)
    win.show()

    failures = []

    def check():
        try:
            # 让高亮器完成渲染
            app.processEvents()
            win.left_pane.grab().toImage().save("_pane_left.png")
            win.right_pane.grab().toImage().save("_pane_right.png")
            l_img = QImage("_pane_left.png")
            r_img = QImage("_pane_right.png")

            # 浅色主题：替换行背景 #fff8c5；字符删除 #ffb0b0；字符插入 #9fe8a8
            replace_bg = (255, 248, 197)
            del_bg = (255, 176, 176)
            ins_bg = (159, 232, 168)

            left_has_replace = has_color(l_img, replace_bg)
            left_has_del = has_color(l_img, del_bg)
            right_has_replace = has_color(r_img, replace_bg)
            right_has_ins = has_color(r_img, ins_bg)

            print(f"left replace_bg={left_has_replace} del_char={left_has_del}")
            print(f"right replace_bg={right_has_replace} ins_char={right_has_ins}")
            assert left_has_replace and right_has_replace, "替换行背景未绘制"
            assert left_has_del, "左侧字符删除色未绘制"
            assert right_has_ins, "右侧字符插入色未绘制"

            # 语义颜色：键名改动橙色 #ffd9b3 / 值改动蓝色 #cfe3ff
            win.left_pane.setPlainText('{"name": "Alice"}\n{"age": 18}\n')
            win.right_pane.setPlainText('{"nick": "Bob"}\n{"age": 19}\n')
            win._recompute_diff()
            # 将光标移到行尾，避免当前行高亮覆盖差异背景
            from PySide6.QtGui import QTextCursor
            cur = win.left_pane.textCursor()
            cur.movePosition(QTextCursor.MoveOperation.End)
            win.left_pane.setTextCursor(cur)
            app.processEvents()
            win.left_pane.grab().toImage().save("_pane_left3.png")
            l_img3 = QImage("_pane_left3.png")
            key_bg = (255, 217, 179)
            val_bg = (207, 227, 255)
            print("semantic key_bg:", has_color(l_img3, key_bg),
                  "value_bg:", has_color(l_img3, val_bg))
            assert has_color(l_img3, key_bg), "键名改动橙色未绘制"
            assert has_color(l_img3, val_bg), "值改动蓝色未绘制"
            win.left_pane.setPlainText(_ORIGINAL_LEFT)
            win.right_pane.setPlainText(_ORIGINAL_RIGHT)
            win._recompute_diff()

            # 深色主题
            apply_theme(app, "dark")
            win._toggle_theme()
            app.processEvents()
            l_img2 = QImage("_pane_left2.png")
            r_img2 = QImage("_pane_right2.png")
            win.left_pane.grab().toImage().save("_pane_left2.png")
            win.right_pane.grab().toImage().save("_pane_right2.png")
            l_img2 = QImage("_pane_left2.png")
            r_img2 = QImage("_pane_right2.png")
            dark_replace = (58, 51, 32)
            dark_del = (160, 64, 64)
            dark_ins = (45, 122, 63)
            print("dark replace:", has_color(l_img2, dark_replace),
                  "del:", has_color(l_img2, dark_del),
                  "ins:", has_color(r_img2, dark_ins))
            assert has_color(l_img2, dark_replace) and has_color(r_img2, dark_replace)
            assert has_color(l_img2, dark_del) and has_color(r_img2, dark_ins)

            print("PIXEL CHECK OK")
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            failures.append(str(exc))
        finally:
            win.close()
            app.quit()

    QTimer.singleShot(800, check)
    app.exec()
    for f in ("_pane_left.png", "_pane_right.png", "_pane_left2.png", "_pane_right2.png"):
        try:
            os.remove(f)
        except OSError:
            pass
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
