"""对比面板：QPlainTextEdit + 行号栏 + 拖拽打开 + 差异状态接入。"""

from __future__ import annotations

import os
from typing import Callable, List, Optional

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QTextCursor, QTextFormat
from PySide6.QtWidgets import QPlainTextEdit, QTextEdit, QWidget

from comparetext.diff.model import Line

_STATUS_COLORS = {
    "equal": None,
    "replace": "replace",
    "delete": "delete",
    "insert": "insert",
}


class LineNumberArea(QWidget):
    def __init__(self, pane: "DiffPane"):
        super().__init__(pane)
        self._pane = pane

    def sizeHint(self) -> QSize:
        return QSize(self._pane.line_number_area_width(), 0)

    def paintEvent(self, event) -> None:
        self._pane.paint_line_numbers(event)


class DiffPane(QPlainTextEdit):
    """带行号栏与拖拽的文本面板。"""

    fileDropped = Signal(str)
    textEdited = Signal()

    def __init__(self, theme: dict, title: str = "", parent=None):
        super().__init__(parent)
        self._theme = theme
        self._title = title
        self._lines_view: List[Line] = []
        self.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))
        self.setAcceptDrops(True)
        self.line_number_area = LineNumberArea(self)

        self.blockCountChanged.connect(self._update_gutter_width)
        self.updateRequest.connect(self._update_gutter)
        self.cursorPositionChanged.connect(self._highlight_current_line)
        self.textChanged.connect(self.textEdited)
        self._update_gutter_width()
        self._highlight_current_line()

        self._on_paste: Optional[Callable[[str], str]] = None

    # ------------------------------------------------------------ 主题/配置
    def set_theme(self, theme: dict) -> None:
        self._theme = theme
        self._update_gutter_width()
        self.viewport().update()

    def set_on_paste(self, cb: Optional[Callable[[str], str]]) -> None:
        """粘贴时回调：返回替换后的全文（用于懒格式化）。"""
        self._on_paste = cb

    # ------------------------------------------------------------ 差异状态
    def set_lines_view(self, lines: List[Line]) -> None:
        self._lines_view = lines

    def lines_view(self) -> List[Line]:
        return self._lines_view

    def line_status(self, block_index: int) -> Optional[str]:
        if 0 <= block_index < len(self._lines_view):
            return self._lines_view[block_index].status
        return None

    # ------------------------------------------------------------ 行号栏
    def line_number_area_width(self) -> int:
        digits = max(3, len(str(max(1, self.blockCount()))))
        return 14 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_gutter_width(self) -> None:
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def _update_gutter(self, rect: QRect, dy: int) -> None:
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_gutter_width()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def paint_line_numbers(self, event) -> None:
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor(self._theme["gutter_bg"]))
        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + round(self.blockBoundingRect(block).height())
        painter.setFont(self.font())

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = block_number + 1
                status = self.line_status(block_number)
                if status and status != "equal":
                    painter.setPen(QColor(self._theme[f"char_{'del' if status == 'delete' else 'ins'}_bg"]))
                else:
                    painter.setPen(QColor(self._theme["gutter_fg"]))
                painter.drawText(0, top, self.line_number_area.width() - 6,
                                 self.fontMetrics().height(), Qt.AlignRight, str(number))
            block = block.next()
            top = bottom
            bottom = top + round(self.blockBoundingRect(block).height())
            block_number += 1

    # ------------------------------------------------------------ 当前行高亮
    def _highlight_current_line(self) -> None:
        sel = QTextEdit.ExtraSelection()
        sel.format.setBackground(QColor(self._theme["selection"]))
        sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
        sel.cursor = self.textCursor()
        sel.cursor.clearSelection()
        self.setExtraSelections([sel])

    # ------------------------------------------------------------ 拖拽打开
    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            path = event.mimeData().urls()[0].toLocalFile()
            if path and os.path.isfile(path):
                self.fileDropped.emit(path)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

    # ------------------------------------------------------------ 粘贴懒格式化
    def insertFromMimeData(self, source) -> None:
        if self._on_paste is not None and source.hasText():
            new_text = self._on_paste(source.text())
            if new_text is not None:
                cursor = self.textCursor()
                cursor.insertText(new_text)
                return
        super().insertFromMimeData(source)
