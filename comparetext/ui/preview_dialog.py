"""格式化前后预览对话框。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from comparetext.format import FORMAT_TYPES, FormatConfig, format_text


class PreviewDialog(QDialog):
    """显示"原始 vs 格式化后"，可一键应用。"""

    def __init__(self, text: str, fmt: str, cfg: FormatConfig, title: str = "格式化预览",
                 theme: dict | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(900, 560)
        self._result = format_text(text, fmt, cfg)
        self._applied = False

        layout = QVBoxLayout(self)
        used = FORMAT_TYPES.get(self._result.used, "—") if self._result.used else "未匹配到格式"
        info = QLabel(
            f"格式：{FORMAT_TYPES.get(fmt, fmt)}　→　实际使用：{used}"
            + (f"　（{self._result.error}）" if not self._result.ok else "")
        )
        layout.addWidget(info)

        splitter = QSplitter(Qt.Horizontal)
        orig = QWidget()
        ov = QVBoxLayout(orig)
        ov.addWidget(QLabel("原始内容"))
        from comparetext.ui.diffpane import DiffPane

        self.orig_pane = DiffPane(theme or {}, "原始")
        self.orig_pane.setPlainText(text)
        self.orig_pane.setReadOnly(True)
        ov.addWidget(self.orig_pane)

        new = QWidget()
        nv = QVBoxLayout(new)
        nv.addWidget(QLabel("格式化后"))
        self.new_pane = DiffPane(theme or {}, "格式化后")
        self.new_pane.setPlainText(self._result.text)
        self.new_pane.setReadOnly(True)
        nv.addWidget(self.new_pane)

        splitter.addWidget(orig)
        splitter.addWidget(new)
        splitter.setSizes([450, 450])
        layout.addWidget(splitter, 1)

        btn_row = QHBoxLayout()
        self.apply_btn = QPushButton("应用格式化")
        self.apply_btn.setEnabled(self._result.ok and self._result.text != text)
        self.apply_btn.clicked.connect(self._on_apply)
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.reject)
        btn_row.addStretch(1)
        btn_row.addWidget(self.apply_btn)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _on_apply(self) -> None:
        self._applied = True
        self.accept()

    def formatted_text(self) -> str:
        return self._result.text

    def was_applied(self) -> bool:
        return self._applied
