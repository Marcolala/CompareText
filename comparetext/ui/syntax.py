"""差异 + 语法高亮器。

一个 QSyntaxHighlighter 同时承载两层：
  1. 差异状态背景（整行 + 字符级）；
  2. Pygments 语法着色（整篇词法，按行缓存，内容变更后重建）。
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtWidgets import QTextEdit

from comparetext.diff.model import CharOp

try:
    from pygments import lex
    from pygments.lexers import get_lexer_by_name
    from pygments.token import Token
except Exception:  # pragma: no cover
    lex = None
    get_lexer_by_name = None
    Token = None

#: 超过该字符数时关闭语法高亮（保证大文件编辑性能）
SYNTAX_MAX_CHARS = 2_000_000

_LEXERS = {"json": "json", "sql": "sql", "java": "java"}


def _fmt(bg: Optional[str] = None, fg: Optional[str] = None) -> QTextCharFormat:
    f = QTextCharFormat()
    if bg:
        f.setBackground(QColor(bg))
    if fg:
        f.setForeground(QColor(fg))
    return f


class DiffSyntaxHighlighter(QSyntaxHighlighter):
    def __init__(self, document, theme: dict):
        super().__init__(document)
        self._theme = theme
        self._lexer = None
        self._diff_state: Dict[int, Tuple[str, Optional[List[CharOp]]]] = {}
        self._token_cache: Dict[int, List[Tuple[int, int, object]]] = {}
        self._cache_version = -1
        self._syntax_off_reason = ""

    # ------------------------------------------------------------ 对外接口
    def set_theme(self, theme: dict) -> None:
        self._theme = theme
        self.rehighlight()

    def set_syntax(self, name: Optional[str]) -> None:
        """name: None | 'json' | 'sql' | 'java'。"""
        if get_lexer_by_name is None:
            self._lexer = None
            return
        self._lexer = get_lexer_by_name(_LEXERS[name]) if name in _LEXERS else None
        self._token_cache = {}
        self._cache_version = -1
        self._syntax_off_reason = ""
        self.rehighlight()

    def set_diff_state(self, state: Dict[int, Tuple[str, Optional[List[CharOp]]]]) -> None:
        self._diff_state = state
        self.rehighlight()

    # ------------------------------------------------------------ 词法缓存
    def _rebuild_cache(self) -> None:
        self._token_cache = {}
        doc = self.document()
        text = doc.toPlainText()
        rev = doc.revision()
        if self._lexer is None or not text:
            self._cache_version = rev
            return
        if len(text) > SYNTAX_MAX_CHARS:
            self._syntax_off_reason = "文件过大，已关闭语法高亮"
            self._cache_version = rev
            return
        self._syntax_off_reason = ""
        try:
            toks = lex(text, self._lexer)
            line = 0
            offset = 0
            for tok, value in toks:
                parts = value.split("\n")
                for pi, part in enumerate(parts):
                    if part:
                        self._token_cache.setdefault(line, []).append((offset, len(part), tok))
                        offset += len(part)
                    if pi < len(parts) - 1:
                        line += 1
                        offset = 0
        except Exception:  # pragma: no cover
            pass
        self._cache_version = rev

    def _tokens_for(self, idx: int) -> List[Tuple[int, int, object]]:
        rev = self.document().revision()
        if self._cache_version != rev:
            self._rebuild_cache()
        return self._token_cache.get(idx, [])

    @property
    def syntax_off_reason(self) -> str:
        return self._syntax_off_reason

    # ------------------------------------------------------------ 着色
    def _syntax_fg(self, tok) -> Optional[str]:
        colors = self._theme["syntax_colors"]
        if tok in Token.Keyword:
            return colors["keyword"]
        if tok in Token.String:
            return colors["string"]
        if tok in Token.Number:
            return colors["number"]
        if tok in Token.Comment:
            return colors["comment"]
        if tok in Token.Name.Function:
            return colors["function"]
        if tok in Token.Name.Class:
            return colors["class"]
        if tok in Token.Name:
            return colors["name"]
        if tok in Token.Operator:
            return colors["operator"]
        if tok in Token.Punctuation:
            return colors["punct"]
        return None

    def highlightBlock(self, text: str) -> None:
        idx = self.currentBlock().blockNumber()
        state = self._diff_state.get(idx)

        # 1) 整行差异背景
        line_bg = None
        char_ops: Optional[List[CharOp]] = None
        if state:
            status, char_ops = state
            line_bg = self._theme.get(f"line_{status}_bg")
            if line_bg and len(text) > 0:
                self.setFormat(0, len(text), _fmt(bg=line_bg))

        # 2) 语法着色（与行背景合并）
        if self._lexer and text:
            for start, length, tok in self._tokens_for(idx):
                fg = self._syntax_fg(tok)
                if fg:
                    self.setFormat(start, length, _fmt(bg=line_bg, fg=fg))

        # 3) 字符级差异背景（最后设置，优先级最高）
        if char_ops and text:
            pos = 0
            for op in char_ops:
                n = len(op.text)
                if op.tag == "=":
                    pos += n
                    continue
                bg = self._theme["char_del_bg"] if op.tag == "-" else self._theme["char_ins_bg"]
                self.setFormat(pos, n, _fmt(bg=bg))
                pos += n
