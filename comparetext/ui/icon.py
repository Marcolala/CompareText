"""应用图标：运行时用 QPainter 程序化生成（不依赖外部资源文件）。

设计：深色圆角底 + 左右两个浅色"文本面板"，左侧第 2 行红色（删除），
右侧对应行绿色（新增）——简洁表达"双栏文本对比"。
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

BG_TOP = "#2d333b"
BG_BOTTOM = "#161b22"
PANEL = "#f6f8fa"
LINE = "#8b949e"
DEL = "#f85149"
INS = "#3fb950"

_SIZES = (16, 24, 32, 48, 64, 128, 256)


def _rounded_rect(x: float, y: float, w: float, h: float, r: float) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(QRectF(x, y, w, h), r, r)
    return path


def draw_icon_shape(painter: QPainter, size: int) -> None:
    """在 size×size 的画布上绘制图标主体（调用方负责清空画布）。"""
    S = float(size)
    painter.setRenderHint(QPainter.Antialiasing, True)

    # 背景
    grad = QLinearGradient(QPointF(0, 0), QPointF(0, S))
    grad.setColorAt(0.0, QColor(BG_TOP))
    grad.setColorAt(1.0, QColor(BG_BOTTOM))
    painter.setPen(QPen(Qt.NoPen))
    painter.setBrush(grad)
    painter.drawPath(_rounded_rect(0, 0, S, S, 0.20 * S))

    # 两个面板
    pw = 0.36 * S
    gap = 0.08 * S
    x1 = (S - 2 * pw - gap) / 2.0
    y0 = 0.20 * S
    ph = 0.60 * S
    panel_rad = 0.06 * S
    painter.setBrush(QColor(PANEL))
    painter.drawPath(_rounded_rect(x1, y0, pw, ph, panel_rad))
    painter.drawPath(_rounded_rect(x1 + pw + gap, y0, pw, ph, panel_rad))

    # 文本行（左右各 4 行，第 2 行为差异：左红右绿）
    n_lines = 4
    line_h = max(0.05 * S, 1.0)
    inset = 0.10 * pw
    line_gap = (ph - n_lines * line_h) / (n_lines + 1)
    for i in range(n_lines):
        y = y0 + line_gap + i * (line_h + line_gap)
        for side in (0, 1):
            if i == 1:
                color = DEL if side == 0 else INS
            else:
                color = LINE
            painter.setBrush(QColor(color))
            lx = (x1 if side == 0 else x1 + pw + gap) + inset
            painter.drawPath(_rounded_rect(lx, y, pw - 2 * inset, line_h, line_h / 2))


def make_app_icon() -> QIcon:
    """生成多分辨率 QIcon。"""
    icon = QIcon()
    for s in _SIZES:
        pm = QPixmap(s, s)
        pm.fill(QColor(0, 0, 0, 0))
        painter = QPainter(pm)
        draw_icon_shape(painter, s)
        painter.end()
        icon.addPixmap(pm)
    return icon
