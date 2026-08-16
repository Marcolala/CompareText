"""浅色 / 深色主题：颜色定义、样式表、应用入口。"""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

LIGHT = {
    "name": "light",
    "window_bg": "#f6f8fa",
    "panel_bg": "#ffffff",
    "text": "#1f2328",
    "muted": "#57606a",
    "border": "#d0d7de",
    "gutter_bg": "#eef1f4",
    "gutter_fg": "#8c959f",
    "selection": "#b8d4f5",
    "line_equal_bg": "#ffffff",
    "line_delete_bg": "#ffe9e9",
    "line_insert_bg": "#e6ffec",
    "line_replace_bg": "#fff8c5",
    "line_replace_key_bg": "#ffd9b3",    # JSON 键名改动 → 橙色
    "line_replace_value_bg": "#cfe3ff",  # JSON 值改动 → 蓝色
    "char_del_bg": "#ffb0b0",
    "char_ins_bg": "#9fe8a8",
    "syntax_colors": {
        "keyword": "#cf222e",
        "string": "#0a3069",
        "number": "#0550ae",
        "comment": "#6e7781",
        "function": "#8250df",
        "class": "#953800",
        "name": "#1f2328",
        "operator": "#57606a",
        "punct": "#57606a",
    },
}

DARK = {
    "name": "dark",
    "window_bg": "#0d1117",
    "panel_bg": "#161b22",
    "text": "#e6edf3",
    "muted": "#8b949e",
    "border": "#30363d",
    "gutter_bg": "#0f141a",
    "gutter_fg": "#6e7681",
    "selection": "#1f4d8f",
    "line_equal_bg": "#161b22",
    "line_delete_bg": "#3d1d1d",
    "line_insert_bg": "#16321b",
    "line_replace_bg": "#3a3320",
    "line_replace_key_bg": "#4a3017",
    "line_replace_value_bg": "#1d3a5f",
    "char_del_bg": "#a04040",
    "char_ins_bg": "#2d7a3f",
    "syntax_colors": {
        "keyword": "#ff7b72",
        "string": "#a5d6ff",
        "number": "#79c0ff",
        "comment": "#8b949e",
        "function": "#d2a8ff",
        "class": "#ffa657",
        "name": "#e6edf3",
        "operator": "#8b949e",
        "punct": "#8b949e",
    },
}

_THEMES = {"light": LIGHT, "dark": DARK}


def get_theme(name: str) -> dict:
    return _THEMES.get(name, LIGHT)


def _stylesheet(t: dict) -> str:
    return f"""
QMainWindow, QDialog {{ background: {t['window_bg']}; }}
QWidget {{ color: {t['text']}; font-size: 13px; }}
QToolBar {{ background: {t['window_bg']}; border-bottom: 1px solid {t['border']}; spacing: 6px; padding: 4px; }}
QStatusBar {{ background: {t['window_bg']}; border-top: 1px solid {t['border']}; color: {t['muted']}; }}
QLabel {{ background: transparent; }}
QLabel#paneTitle {{ font-weight: 600; }}
QPlainTextEdit {{
    background: {t['panel_bg']}; color: {t['text']};
    border: 1px solid {t['border']}; border-radius: 4px;
    selection-background-color: {t['selection']};
    font-family: Consolas, 'Courier New', monospace; font-size: 13px;
}}
QComboBox, QLineEdit, QSpinBox {{
    background: {t['panel_bg']}; color: {t['text']};
    border: 1px solid {t['border']}; border-radius: 4px; padding: 2px 6px;
}}
QComboBox QAbstractItemView {{ background: {t['panel_bg']}; color: {t['text']}; selection-background-color: {t['selection']}; }}
QPushButton {{
    background: {t['panel_bg']}; color: {t['text']};
    border: 1px solid {t['border']}; border-radius: 4px; padding: 3px 10px;
}}
QPushButton:hover {{ background: {t['gutter_bg']}; }}
QPushButton:checked {{ background: {t['selection']}; }}
QCheckBox {{ background: transparent; spacing: 4px; }}
QMenuBar {{ background: {t['window_bg']}; }}
QMenuBar::item:selected {{ background: {t['selection']}; }}
QMenu {{ background: {t['panel_bg']}; border: 1px solid {t['border']}; }}
QMenu::item:selected {{ background: {t['selection']}; }}
QToolTip {{ background: {t['panel_bg']}; color: {t['text']}; border: 1px solid {t['border']}; }}
QTabWidget::pane {{ border: 1px solid {t['border']}; }}
QHeaderView::section {{ background: {t['gutter_bg']}; color: {t['muted']}; border: 1px solid {t['border']}; }}
QScrollBar:vertical {{ background: {t['window_bg']}; width: 12px; }}
QScrollBar::handle:vertical {{ background: {t['border']}; border-radius: 5px; min-height: 24px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: {t['window_bg']}; height: 12px; }}
QScrollBar::handle:horizontal {{ background: {t['border']}; border-radius: 5px; min-width: 24px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
"""


def apply_theme(app: QApplication, name: str) -> dict:
    """应用主题并返回主题字典。"""
    t = get_theme(name)
    app.setStyleSheet(_stylesheet(t))
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(t["window_bg"]))
    pal.setColor(QPalette.Base, QColor(t["panel_bg"]))
    pal.setColor(QPalette.Text, QColor(t["text"]))
    pal.setColor(QPalette.WindowText, QColor(t["text"]))
    pal.setColor(QPalette.Button, QColor(t["panel_bg"]))
    pal.setColor(QPalette.ButtonText, QColor(t["text"]))
    pal.setColor(QPalette.Highlight, QColor(t["selection"]))
    pal.setColor(QPalette.HighlightedText, QColor(t["text"]))
    app.setPalette(pal)
    return t
