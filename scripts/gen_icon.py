"""生成应用图标资产：assets/icon.ico（多尺寸）+ assets/icon.png（256）。

用法：python scripts/gen_icon.py
输出的 .ico 使用 PNG 压缩条目（Windows Vista+ 标准），供 PyInstaller --icon 与
快捷方式使用；运行时窗口图标由 comparetext.ui.icon.make_app_icon() 程序化生成。
"""

from __future__ import annotations

import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap

from comparetext.ui.icon import _SIZES, draw_icon_shape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")


def render_png(size: int) -> bytes:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    painter = QPainter(img)
    draw_icon_shape(painter, size)
    painter.end()
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(ba.data())


def write_ico(path: str, pngs: dict) -> None:
    """把 {size: png_bytes} 写入标准 ICO（PNG 压缩条目）。"""
    items = sorted(pngs.items())
    count = len(items)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + 16 * count
    entries = []
    data = b""
    for size, png in items:
        b = size if size < 256 else 0
        entries.append(struct.pack("<BBBBHHII", b, b, 0, 0, 1, 32, len(png), offset))
        offset += len(png)
        data += png
    with open(path, "wb") as f:
        f.write(header + b"".join(entries) + data)


def verify_colors(size: int = 128) -> None:
    """校验图标中红/绿差异行与面板颜色确实绘制。"""
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    painter = QPainter(img)
    draw_icon_shape(painter, size)
    painter.end()

    def has(rgb, tol=10):
        for y in range(size):
            for x in range(size):
                c = img.pixelColor(x, y)
                if c.alpha() > 0 and abs(c.red() - rgb[0]) <= tol and \
                        abs(c.green() - rgb[1]) <= tol and abs(c.blue() - rgb[2]) <= tol:
                    return True
        return False

    assert has((248, 81, 73)), "红色删除行未绘制"     # DEL
    assert has((63, 185, 80)), "绿色新增行未绘制"     # INS
    assert has((246, 248, 250)), "面板未绘制"         # PANEL
    print("icon colors OK")


def main() -> int:
    os.makedirs(ASSETS, exist_ok=True)
    pngs = {}
    for s in _SIZES:
        pngs[s] = render_png(s)
    ico_path = os.path.join(ASSETS, "icon.ico")
    write_ico(ico_path, pngs)
    with open(os.path.join(ASSETS, "icon.png"), "wb") as f:
        f.write(pngs[256])
    verify_colors()
    print(f"written {ico_path} ({os.path.getsize(ico_path)} bytes, {len(pngs)} sizes)")
    print(f"written {os.path.join(ASSETS, 'icon.png')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
