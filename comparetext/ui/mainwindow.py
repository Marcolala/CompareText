"""主窗口：双栏对比、格式化工具栏、忽略规则、主题、导出、合并复制。"""

from __future__ import annotations

import os
from typing import Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QToolBar,
    QVBoxLayout,
    QWidget,
    QCheckBox,
)

from comparetext import APP_NAME, __version__
from comparetext.diff import IgnoreOptions, compute_diff, find_block
from comparetext.format import FORMAT_TYPES, FormatConfig, detect_format, format_text
from comparetext.ui.diffpane import DiffPane
from comparetext.ui.preview_dialog import PreviewDialog
from comparetext.ui.settings_dialog import SettingsDialog
from comparetext.ui.syntax import DiffSyntaxHighlighter
from comparetext.ui.themes import apply_theme, get_theme

_SAMPLE_LEFT = """{
  "project": "CompareText",
  "version": 1,
  "features": [
    "diff",
    "highlight",
    "format"
  ],
  "enabled": true
}
"""

_SAMPLE_RIGHT = """{
  "project": "CompareText",
  "version": 2,
  "features": [
    "diff",
    "highlight",
    "format",
    "export"
  ],
  "enabled": false,
  "license": "MIT"
}
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — 文本对比 v{__version__}")
        self.resize(1360, 840)
        self.theme_name = "light"
        self.theme = get_theme(self.theme_name)
        self.format_cfg = FormatConfig()
        self.current_diff = None
        self.left_title = "左侧"
        self.right_title = "右侧"
        self._sync_lock = False
        self._left_fmt = "auto"
        self._right_fmt = "auto"

        self._build_ui()
        self._rediff_timer = QTimer(self)
        self._rediff_timer.setSingleShot(True)
        self._rediff_timer.setInterval(350)
        self._rediff_timer.timeout.connect(self._recompute_diff)

        self.load_sample()
        self._recompute_diff()

    # ---------------------------------------------------------------- UI 构建
    def _build_ui(self) -> None:
        # 两侧面板容器
        self.left_pane = DiffPane(self.theme, "左侧")
        self.right_pane = DiffPane(self.theme, "右侧")
        self.left_hl = DiffSyntaxHighlighter(self.left_pane.document(), self.theme)
        self.right_hl = DiffSyntaxHighlighter(self.right_pane.document(), self.theme)

        for pane in (self.left_pane, self.right_pane):
            pane.textEdited.connect(self._schedule_rediff)
        self.left_pane.fileDropped.connect(lambda p: self._load_file("left", p))
        self.right_pane.fileDropped.connect(lambda p: self._load_file("right", p))
        self.left_pane.set_on_paste(self._paste_transform("left"))
        self.right_pane.set_on_paste(self._paste_transform("right"))

        # 滚动同步
        self.left_pane.verticalScrollBar().valueChanged.connect(
            lambda v: self._sync_scroll("right", v))
        self.right_pane.verticalScrollBar().valueChanged.connect(
            lambda v: self._sync_scroll("left", v))

        left_box = self._pane_box("left")
        right_box = self._pane_box("right")

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_box)
        splitter.addWidget(right_box)
        splitter.setSizes([675, 675])
        splitter.setChildrenCollapsible(False)
        self.setCentralWidget(splitter)

        self._build_toolbar()
        self._build_menu()

        self.statusBar().showMessage("就绪")
        self.stats_label = QLabel("")
        self.statusBar().addPermanentWidget(self.stats_label)

    def _pane_box(self, side: str) -> QWidget:
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(4, 4, 4, 2)
        layout.setSpacing(4)

        head = QHBoxLayout()
        title = QLabel(self.left_title if side == "left" else self.right_title)
        title.setObjectName("paneTitle")
        title.setMinimumWidth(90)

        combo = QComboBox()
        for key, label in FORMAT_TYPES.items():
            combo.addItem(label, key)
        combo.setCurrentIndex(max(0, combo.findData("auto")))

        fmt_btn = QPushButton("格式化")
        prev_btn = QPushButton("预览")

        if side == "left":
            self.left_title_label = title
            self.left_combo = combo
            self.left_fmt_btn = fmt_btn
            self.left_prev_btn = prev_btn
        else:
            self.right_title_label = title
            self.right_combo = combo
            self.right_fmt_btn = fmt_btn
            self.right_prev_btn = prev_btn

        combo.currentIndexChanged.connect(
            lambda _: self._on_format_combo(side))
        fmt_btn.clicked.connect(lambda: self._format_side(side))
        prev_btn.clicked.connect(lambda: self._preview_side(side))

        head.addWidget(title)
        head.addWidget(combo)
        head.addWidget(fmt_btn)
        head.addWidget(prev_btn)
        head.addStretch(1)
        layout.addLayout(head)
        layout.addWidget(self.left_pane if side == "left" else self.right_pane, 1)
        return box

    def _build_toolbar(self) -> None:
        tb = QToolBar("主工具栏")
        tb.setMovable(False)
        self.addToolBar(tb)

        self.auto_fmt_check = QCheckBox("自动格式化")
        self.auto_fmt_check.setToolTip("打开/粘贴时按所选格式自动排版（懒格式化）")
        self.auto_fmt_check.setChecked(True)
        tb.addWidget(self.auto_fmt_check)

        tb.addSeparator()

        self.ignore_ws = QCheckBox("忽略空格")
        self.ignore_case = QCheckBox("忽略大小写")
        self.ignore_blank = QCheckBox("忽略空行")
        for cb in (self.ignore_ws, self.ignore_case, self.ignore_blank):
            cb.setToolTip("仅影响差异匹配，不修改原文")
            cb.toggled.connect(lambda _: self._recompute_diff())
            tb.addWidget(cb)

        tb.addSeparator()
        self.theme_action = QAction("🌓 深色", self)
        self.theme_action.triggered.connect(self._toggle_theme)
        tb.addAction(self.theme_action)

        self.settings_action = QAction("⚙ 设置", self)
        self.settings_action.triggered.connect(self._open_settings)
        tb.addAction(self.settings_action)

        tb.addSeparator()
        self.export_html_action = QAction("导出 HTML", self)
        self.export_html_action.triggered.connect(self._export_html)
        tb.addAction(self.export_html_action)
        self.export_md_action = QAction("导出 Markdown", self)
        self.export_md_action.triggered.connect(self._export_md)
        tb.addAction(self.export_md_action)

        tb.addSeparator()
        self.copy_l2r = QAction("← 复制到右", self)
        self.copy_l2r.setToolTip("将左侧光标所在差异块复制到右侧")
        self.copy_l2r.triggered.connect(lambda: self._copy_block("left", "right"))
        tb.addAction(self.copy_l2r)
        self.copy_r2l = QAction("→ 复制到左", self)
        self.copy_r2l.setToolTip("将右侧光标所在差异块复制到左侧")
        self.copy_r2l.triggered.connect(lambda: self._copy_block("right", "left"))
        tb.addAction(self.copy_r2l)

    def _build_menu(self) -> None:
        menubar = self.menuBar()
        file_menu = menubar.addMenu("文件(&F)")
        act_open_left = QAction("打开左侧…", self)
        act_open_left.setShortcut(QKeySequence("Ctrl+O"))
        act_open_left.triggered.connect(lambda: self._open_file_dialog("left"))
        file_menu.addAction(act_open_left)
        act_open_right = QAction("打开右侧…", self)
        act_open_right.setShortcut(QKeySequence("Ctrl+Shift+O"))
        act_open_right.triggered.connect(lambda: self._open_file_dialog("right"))
        file_menu.addAction(act_open_right)
        file_menu.addSeparator()
        act_sample = QAction("载入示例", self)
        act_sample.triggered.connect(self.load_sample)
        file_menu.addAction(act_sample)
        file_menu.addSeparator()
        act_quit = QAction("退出", self)
        act_quit.setShortcut(QKeySequence("Ctrl+Q"))
        act_quit.triggered.connect(self.close)
        file_menu.addAction(act_quit)

        view_menu = menubar.addMenu("视图(&V)")
        act_theme = QAction("切换主题", self)
        act_theme.setShortcut(QKeySequence("Ctrl+T"))
        act_theme.triggered.connect(self._toggle_theme)
        view_menu.addAction(act_theme)
        act_rediff = QAction("重新对比", self)
        act_rediff.setShortcut(QKeySequence("F5"))
        act_rediff.triggered.connect(self._recompute_diff)
        view_menu.addAction(act_rediff)

        help_menu = menubar.addMenu("帮助(&H)")
        act_about = QAction("关于", self)
        act_about.triggered.connect(self._about)
        help_menu.addAction(act_about)

    # ---------------------------------------------------------------- 滚动同步
    def _sync_scroll(self, target: str, value: int) -> None:
        if self._sync_lock:
            return
        self._sync_lock = True
        pane = self.right_pane if target == "right" else self.left_pane
        pane.verticalScrollBar().setValue(value)
        self._sync_lock = False

    # ---------------------------------------------------------------- 对比
    def _schedule_rediff(self) -> None:
        self._rediff_timer.start()

    def ignore_options(self) -> IgnoreOptions:
        return IgnoreOptions(
            ignore_whitespace=self.ignore_ws.isChecked(),
            ignore_case=self.ignore_case.isChecked(),
            ignore_blank_lines=self.ignore_blank.isChecked(),
        )

    def _recompute_diff(self) -> None:
        left_text = self.left_pane.toPlainText()
        right_text = self.right_pane.toPlainText()
        self.current_diff = compute_diff(left_text, right_text, self.ignore_options())

        left_state = {
            i: (line.status, line.char_ops)
            for i, line in enumerate(self.current_diff.left_view)
            if line.status != "equal"
        }
        right_state = {
            i: (line.status, line.char_ops)
            for i, line in enumerate(self.current_diff.right_view)
            if line.status != "equal"
        }
        self.left_pane.set_lines_view(self.current_diff.left_view)
        self.right_pane.set_lines_view(self.current_diff.right_view)
        self.left_hl.set_diff_state(left_state)
        self.right_hl.set_diff_state(right_state)
        self._update_syntax("left")
        self._update_syntax("right")
        self._update_stats()

    def _update_syntax(self, side: str) -> None:
        pane = self.left_pane if side == "left" else self.right_pane
        hl = self.left_hl if side == "left" else self.right_hl
        fmt = self._left_fmt if side == "left" else self._right_fmt
        text = pane.toPlainText()
        if fmt in ("json", "sql", "java"):
            name = fmt
        elif fmt == "auto":
            name = detect_format(text)
        else:
            name = None
        hl.set_syntax(name)
        if hl.syntax_off_reason:
            self.statusBar().showMessage(hl.syntax_off_reason, 5000)

    def _update_stats(self) -> None:
        if self.current_diff is None:
            return
        s = self.current_diff.stats
        self.stats_label.setText(
            f"差异 {s['changed_blocks']} 处 · +{s['inserted']} / -{s['deleted']} / "
            f"~{s['changed']} 行 · 左 {len(self.current_diff.left_view)} 行 · "
            f"右 {len(self.current_diff.right_view)} 行"
        )

    # ---------------------------------------------------------------- 格式化
    def _on_format_combo(self, side: str) -> None:
        combo = self.left_combo if side == "left" else self.right_combo
        fmt = combo.currentData()
        if side == "left":
            self._left_fmt = fmt
        else:
            self._right_fmt = fmt
        if fmt == "auto":
            self._update_syntax(side)
            return
        if self.auto_fmt_check.isChecked() and fmt != "none":
            self._format_side(side, silent=True)
        else:
            self._update_syntax(side)

    def _format_side(self, side: str, silent: bool = False) -> None:
        pane = self.left_pane if side == "left" else self.right_pane
        fmt = self._left_fmt if side == "left" else self._right_fmt
        if fmt == "none":
            return
        text = pane.toPlainText()
        res = format_text(text, fmt, self.format_cfg)
        if res.used and res.text != text:
            pane.setPlainText(res.text)
        if not silent:
            if res.ok and res.used:
                self.statusBar().showMessage(
                    f"{'左' if side == 'left' else '右'}侧已按 {FORMAT_TYPES[res.used]} 排版", 4000)
            elif res.error:
                self.statusBar().showMessage(
                    f"{'左' if side == 'left' else '右'}侧格式化失败：{res.error}", 6000)
            else:
                self.statusBar().showMessage("未匹配到可格式化内容", 3000)

    def _preview_side(self, side: str) -> None:
        pane = self.left_pane if side == "left" else self.right_pane
        fmt = self._left_fmt if side == "left" else self._right_fmt
        if fmt == "none":
            QMessageBox.information(self, "预览", "当前侧未启用格式化。")
            return
        dlg = PreviewDialog(pane.toPlainText(), fmt, self.format_cfg,
                            title=f"{'左' if side == 'left' else '右'}侧格式化预览",
                            theme=self.theme, parent=self)
        if dlg.exec() and dlg.was_applied():
            pane.setPlainText(dlg.formatted_text())

    def _paste_transform(self, side: str):
        def transform(pasted: str) -> Optional[str]:
            if not self.auto_fmt_check.isChecked():
                return None
            fmt = self._left_fmt if side == "left" else self._right_fmt
            if fmt == "none":
                return None
            res = format_text(pasted, fmt, self.format_cfg)
            if res.used and res.text != pasted:
                return res.text
            return None
        return transform

    # ---------------------------------------------------------------- 文件
    def _open_file_dialog(self, side: str) -> None:
        path, _ = QFileDialog.getOpenFileName(self, f"打开{'左侧' if side == 'left' else '右侧'}文件")
        if path:
            self._load_file(side, path)

    def _load_file(self, side: str, path: str) -> None:
        try:
            with open(path, "rb") as f:
                raw = f.read()
            text = self._decode(raw)
        except OSError as exc:
            QMessageBox.warning(self, "打开失败", str(exc))
            return
        pane = self.left_pane if side == "left" else self.right_pane
        pane.setPlainText(text)
        title = os.path.basename(path)
        if side == "left":
            self.left_title = title
            self.left_title_label.setText(title)
        else:
            self.right_title = title
            self.right_title_label.setText(title)
        self.statusBar().showMessage(f"已打开：{path}", 5000)
        if self.auto_fmt_check.isChecked():
            self._format_side(side, silent=True)
        self._recompute_diff()

    @staticmethod
    def _decode(raw: bytes) -> str:
        for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="replace")

    def load_sample(self) -> None:
        self.left_pane.setPlainText(_SAMPLE_LEFT)
        self.right_pane.setPlainText(_SAMPLE_RIGHT)
        self.left_title = "示例：version 1"
        self.right_title = "示例：version 2"
        self.left_title_label.setText(self.left_title)
        self.right_title_label.setText(self.right_title)

    # ---------------------------------------------------------------- 合并复制
    def _copy_block(self, src_side: str, dst_side: str) -> None:
        if self.current_diff is None:
            return
        src_pane = self.left_pane if src_side == "left" else self.right_pane
        dst_pane = self.left_pane if dst_side == "left" else self.right_pane
        line_idx = src_pane.textCursor().blockNumber()
        block = find_block(self.current_diff.blocks, src_side, line_idx)
        if block is None:
            self.statusBar().showMessage("光标处没有差异块", 3000)
            return
        view = self.current_diff.left_view if src_side == "left" else self.current_diff.right_view
        if src_side == "left":
            s, e = block.left_start, block.left_end
            d0, d1 = block.right_start, block.right_end
        else:
            s, e = block.right_start, block.right_end
            d0, d1 = block.left_start, block.left_end
        text = "\n".join(line.text for line in view[s:e])

        doc = dst_pane.document()
        count = doc.blockCount()
        start_pos = doc.findBlockByNumber(d0).position()
        if d1 >= count:
            last = doc.findBlockByNumber(count - 1)
            end_pos = last.position() + max(0, last.length() - 1)
        else:
            end_pos = doc.findBlockByNumber(d1).position()
        cursor = QTextCursor(doc)
        cursor.setPosition(start_pos)
        cursor.setPosition(end_pos, QTextCursor.KeepAnchor)
        cursor.insertText(text)
        self.statusBar().showMessage(
            f"已将{'左' if src_side == 'left' else '右'}侧差异块复制到对侧", 4000)
        self._schedule_rediff()

    # ---------------------------------------------------------------- 主题/设置
    def _toggle_theme(self) -> None:
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self.theme = apply_theme(QApplication.instance(), self.theme_name)
        self.left_hl.set_theme(self.theme)
        self.right_hl.set_theme(self.theme)
        self.left_pane.set_theme(self.theme)
        self.right_pane.set_theme(self.theme)
        self.theme_action.setText("🌕 浅色" if self.theme_name == "dark" else "🌓 深色")

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self.format_cfg, self)
        if dlg.exec():
            self.format_cfg = dlg.config()
            self.statusBar().showMessage("格式化设置已更新", 3000)

    # ---------------------------------------------------------------- 导出
    def _export_html(self) -> None:
        if self.current_diff is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "导出 HTML", "diff_report.html", "HTML 文件 (*.html)")
        if not path:
            return
        from comparetext.export import export_html
        content = export_html(self.current_diff, self.left_title, self.right_title, self.theme_name)
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self.statusBar().showMessage(f"已导出：{path}", 5000)
        except OSError as exc:
            QMessageBox.warning(self, "导出失败", str(exc))

    def _export_md(self) -> None:
        if self.current_diff is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "导出 Markdown", "diff_report.md", "Markdown 文件 (*.md)")
        if not path:
            return
        from comparetext.export import export_markdown
        content = export_markdown(self.current_diff, self.left_title, self.right_title)
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self.statusBar().showMessage(f"已导出：{path}", 5000)
        except OSError as exc:
            QMessageBox.warning(self, "导出失败", str(exc))

    def _about(self) -> None:
        QMessageBox.about(
            self, "关于",
            f"<b>{APP_NAME}</b> v{__version__}<br>"
            "本地文本对比工具（类 Beyond Compare）<br><br>"
            "• 双栏并排 + 字符级差异<br>"
            "• JSON / SQL / Java 集合自动格式化<br>"
            "• 语法高亮 · 忽略规则 · 主题切换<br>"
            "• HTML / Markdown 导出<br><br>"
            "数据仅在本机处理，不上传任何服务器。",
        )
