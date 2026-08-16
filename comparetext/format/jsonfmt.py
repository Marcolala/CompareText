"""JSON / JSON5 格式化。

- 优先使用标准库 json 快速解析；
- 解析失败时回退到内置的 JSON5 子集解析器（支持注释、尾逗号、单引号、
  未加引号的键、十六进制、NaN/Infinity），覆盖常见 "脏数据" 场景；
- 使用自定义序列化器以支持缩进配置与"超深层级压缩"。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple


class FormatError(ValueError):
    pass


@dataclass
class JsonConfig:
    indent: str = "  "          # "  " | "    " | "\t"
    max_nesting: int = 5        # 3 | 5 | 0(不限)


# ---------------------------------------------------------------- JSON5 解析

_TOKEN_RE = re.compile(
    r"""
    (?P<ws>\s+)
  | (?P<comment>//[^\n]*|/\*.*?\*/)
  | (?P<lbrace>\{)
  | (?P<rbrace>\})
  | (?P<lbrack>\[)
  | (?P<rbrack>\])
  | (?P<colon>:)
  | (?P<comma>,)
  | (?P<str>'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")
  | (?P<num>-?(?:0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?))
  | (?P<word>[A-Za-z_$][A-Za-z0-9_$]*)
    """,
    re.VERBOSE | re.DOTALL,
)

_ESCAPES = {
    "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t",
    "v": "\v", "0": "\0", "\\": "\\", "'": "'", '"': '"', "/": "/",
}


def _unescape(s: str) -> str:
    if "\\" not in s:
        return s
    out: List[str] = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        i += 1
        if i >= n:
            out.append("\\")
            break
        e = s[i]
        if e == "u":
            hexpart = s[i + 1 : i + 5]
            if len(hexpart) == 4 and all(ch in "0123456789abcdefABCDEF" for ch in hexpart):
                out.append(chr(int(hexpart, 16)))
                i += 5
            else:
                out.append("\\u")
                i += 1
        elif e in _ESCAPES:
            out.append(_ESCAPES[e])
            i += 1
        else:
            out.append(e)
            i += 1
    return "".join(out)


class _Json5Parser:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.n = len(text)

    def _skip(self) -> None:
        while self.pos < self.n:
            m = _TOKEN_RE.match(self.text, self.pos)
            if not m:
                return
            if m.lastgroup in ("ws", "comment"):
                self.pos = m.end()
            else:
                return

    def _peek(self) -> Tuple[Optional[str], str]:
        self._skip()
        if self.pos >= self.n:
            return None, ""
        m = _TOKEN_RE.match(self.text, self.pos)
        if not m:
            return None, self.text[self.pos]
        return m.lastgroup, m.group()

    def _take(self, expected: str) -> bool:
        self._skip()
        if self.pos < self.n and self.text[self.pos] == expected:
            self.pos += 1
            return True
        return False

    def parse(self) -> Any:
        self._skip()
        if self.pos >= self.n:
            raise FormatError("空内容")
        v = self._value()
        self._skip()
        if self.pos < self.n:
            raise FormatError(f"位置 {self.pos} 存在无法解析的残余内容")
        return v

    def _value(self) -> Any:
        self._skip()
        tag, tok = self._peek()
        if tag == "lbrace":
            return self._object()
        if tag == "lbrack":
            return self._array()
        if tag == "str":
            self.pos += len(tok)
            return _unescape(tok[1:-1])
        if tag == "num":
            self.pos += len(tok)
            if tok.lower().startswith("0x"):
                return int(tok, 16)
            return float(tok) if (("." in tok) or ("e" in tok) or ("E" in tok)) else int(tok)
        if tag == "word":
            self.pos += len(tok)
            if tok == "true":
                return True
            if tok == "false":
                return False
            if tok == "null":
                return None
            if tok == "NaN":
                return float("nan")
            if tok == "Infinity":
                return float("inf")
            if tok == "-Infinity":
                return float("-inf")
            if tok == "undefined":
                return None
            raise FormatError(f"位置 {self.pos}: 无法识别的标识符 '{tok}'")
        raise FormatError(f"位置 {self.pos}: 期望值，实际为 '{tok[:20]}'")

    def _object(self) -> dict:
        self._take("{")
        obj: dict = {}
        self._skip()
        if self._take("}"):
            return obj
        while True:
            self._skip()
            tag, tok = self._peek()
            if tag == "str":
                self.pos += len(tok)
                key = _unescape(tok[1:-1])
            elif tag == "word":
                self.pos += len(tok)
                key = tok
            else:
                raise FormatError(f"位置 {self.pos}: 期望对象键")
            if not self._take(":"):
                raise FormatError(f"位置 {self.pos}: 期望 ':'")
            obj[key] = self._value()
            self._skip()
            if self._take("}"):
                break
            if not self._take(","):
                raise FormatError(f"位置 {self.pos}: 期望 ',' 或 '}}'")
            self._skip()
            if self._take("}"):  # 尾逗号
                break
        return obj

    def _array(self) -> list:
        self._take("[")
        arr: list = []
        self._skip()
        if self._take("]"):
            return arr
        while True:
            arr.append(self._value())
            self._skip()
            if self._take("]"):
                break
            if not self._take(","):
                raise FormatError(f"位置 {self.pos}: 期望 ',' 或 ']'")
            self._skip()
            if self._take("]"):  # 尾逗号
                break
        return arr


def json5_loads(text: str) -> Any:
    """宽松解析（支持注释 / 尾逗号 / 单引号 / 无引号键）。"""
    return _Json5Parser(text).parse()


# ---------------------------------------------------------------- 序列化


def _compact(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def _dump(obj: Any, cfg: JsonConfig, depth: int = 0) -> str:
    indent = cfg.indent
    if cfg.max_nesting and depth >= cfg.max_nesting:
        return _compact(obj)
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return _compact(obj)
    if isinstance(obj, list):
        if not obj:
            return "[]"
        inner = ",\n".join(
            indent * (depth + 1) + _dump(item, cfg, depth + 1) for item in obj
        )
        return "[\n" + inner + "\n" + indent * depth + "]"
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        inner = ",\n".join(
            indent * (depth + 1) + _compact(k) + ": " + _dump(v, cfg, depth + 1)
            for k, v in obj.items()
        )
        return "{\n" + inner + "\n" + indent * depth + "}"
    raise FormatError(f"无法序列化的值: {obj!r}")


def format_json(text: str, cfg: Optional[JsonConfig] = None) -> str:
    """格式化 JSON / JSON5 文本。失败抛出 FormatError。"""
    cfg = cfg or JsonConfig()
    text = text.lstrip("\ufeff \t\r\n")
    if not text.strip():
        raise FormatError("内容为空")
    obj: Any
    try:
        obj = json.loads(text)
    except Exception:
        obj = json5_loads(text)
    out = _dump(obj, cfg)
    return out + "\n"
