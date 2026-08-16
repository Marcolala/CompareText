"""格式化设置对话框。"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QVBoxLayout,
)

from comparetext.format import FormatConfig


class SettingsDialog(QDialog):
    def __init__(self, cfg: FormatConfig, parent=None):
        super().__init__(parent)
        self.setWindowTitle("格式化设置")
        self._cfg = FormatConfig(
            json_indent=cfg.json_indent,
            sql_keyword_case=cfg.sql_keyword_case,
            sql_indent_style=cfg.sql_indent_style,
            java_separator=cfg.java_separator,
            max_nesting=cfg.max_nesting,
            align_map_values=cfg.align_map_values,
        )

        form = QFormLayout()

        self.json_indent = QComboBox()
        for label, value in [("2 空格", "  "), ("4 空格", "    "), ("Tab", "\t")]:
            self.json_indent.addItem(label, value)
        self.json_indent.setCurrentIndex(max(0, self.json_indent.findData(self._cfg.json_indent)))
        form.addRow("JSON 缩进", self.json_indent)

        self.sql_case = QComboBox()
        self.sql_case.addItem("大写", "upper")
        self.sql_case.addItem("小写", "lower")
        self.sql_case.setCurrentIndex(max(0, self.sql_case.findData(self._cfg.sql_keyword_case)))
        form.addRow("SQL 关键字", self.sql_case)

        self.sql_style = QComboBox()
        self.sql_style.addItem("缩进子句", "clause")
        self.sql_style.addItem("缩进条件（对齐）", "condition")
        self.sql_style.setCurrentIndex(max(0, self.sql_style.findData(self._cfg.sql_indent_style)))
        form.addRow("SQL 缩进风格", self.sql_style)

        self.sep = QComboBox()
        self.sep.addItem("每元素换行", "newline")
        self.sep.addItem("逗号加空格", "comma")
        self.sep.setCurrentIndex(max(0, self.sep.findData(self._cfg.java_separator)))
        form.addRow("集合元素分隔", self.sep)

        self.nesting = QComboBox()
        self.nesting.addItem("3 层", 3)
        self.nesting.addItem("5 层", 5)
        self.nesting.addItem("不限", 0)
        idx = self.nesting.findData(self._cfg.max_nesting)
        self.nesting.setCurrentIndex(max(0, idx))
        form.addRow("最大嵌套层级", self.nesting)

        self.align = QCheckBox("键值对冒号/等号对齐")
        self.align.setChecked(self._cfg.align_map_values)
        form.addRow("对齐", self.align)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def config(self) -> FormatConfig:
        return FormatConfig(
            json_indent=self.json_indent.currentData(),
            sql_keyword_case=self.sql_case.currentData(),
            sql_indent_style=self.sql_style.currentData(),
            java_separator=self.sep.currentData(),
            max_nesting=self.nesting.currentData(),
            align_map_values=self.align.isChecked(),
        )
