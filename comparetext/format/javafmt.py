"""Java 集合 / Map / 数组 自定义格式化规则引擎。

识别并格式化：
  - Arrays.asList(...) / List.of(...) / Set.of(...) / Map.of(...) /
    Map.ofEntries(...) / List.copyOf(...) 等容器调用
  - new Type[]{...} 数组初始化
  - 独立 [a, b, c] 列表字面量
  - 键值对形式 {...}（`key: value` 或 `key=value`）
非集合代码保持不变；内部嵌套集合会被递归格式化。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .jsonfmt import FormatError


@dataclass
class JavaConfig:
    indent: str = "    "            # 层级缩进
    separator: str = "newline"      # 'newline' | 'comma'(逗号加空格)
    max_nesting: int = 5            # 3 | 5 | 0(不限)
    align_map_values: bool = True   # 键值对冒号/等号对齐


# ---------------------------------------------------------------- 词法

_TOKEN = re.compile(
    r"""
    (?P<ws>\s+)
  | (?P<comment>//[^\n]*|/\*.*?\*/)
  | (?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
  | (?P<number>\b0[xX][0-9a-fA-F_]+\b|\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?[fFdDlL]?\b)
  | (?P<word>[A-Za-z_$][A-Za-z0-9_$]*)
  | (?P<punct>[{}()\[\],:;=<>+\-*/%&|^!?~.])
    """,
    re.VERBOSE,
)


@dataclass
class Tok:
    type: str   # ws | comment | string | number | word | punct
    text: str


def tokenize(text: str) -> List[Tok]:
    toks: List[Tok] = []
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOKEN.match(text, pos)
        if not m:
            raise FormatError(f"位置 {pos}: 无法识别的字符 {text[pos]!r}")
        toks.append(Tok(m.lastgroup, m.group()))
        pos = m.end()
    return toks


_OPEN = {"(": ")", "[": "]", "{": "}"}
_OPEN_SET = set(_OPEN)


def _match(toks: List[Tok], i: int, open_ch: str, close_ch: str) -> int:
    """返回与 toks[i]（须为 open_ch）匹配的右括号下标。"""
    depth = 0
    for k in range(i, len(toks)):
        t = toks[k]
        if t.type == "punct" and t.text in _OPEN_SET:
            depth += 1
        elif t.type == "punct" and t.text in ("}", "]", ")"):
            depth -= 1
            if depth == 0:
                if t.text != close_ch:
                    raise FormatError(f"位置 {k}: 括号不匹配，期望 {close_ch} 实际 {t.text}")
                return k
    raise FormatError("括号未闭合")


def _prev_significant(toks: List[Tok], i: int) -> Optional[Tok]:
    for k in range(i - 1, -1, -1):
        if toks[k].type not in ("ws", "comment"):
            return toks[k]
    return None


def _next_significant(toks: List[Tok], i: int) -> Optional[Tok]:
    for k in range(i + 1, len(toks)):
        if toks[k].type not in ("ws", "comment"):
            return toks[k]
    return None


def _call_name(toks: List[Tok], open_idx: int) -> str:
    """取 `(` 之前的点分调用名，如 'Arrays.asList' / 'Map.of' / 'of'。"""
    parts: List[str] = []
    k = open_idx - 1
    while k >= 0:
        t = toks[k]
        if t.type == "ws" or t.type == "comment":
            k -= 1
            continue
        if t.type == "word":
            parts.append(t.text)
            k -= 1
            continue
        if t.type == "punct" and t.text == ".":
            k -= 1
            continue
        break
    return ".".join(reversed(parts))


_CONTAINER_QUALIFIERS = {
    "List", "Set", "Map", "Stream", "EnumSet", "EnumMap",
    "ImmutableList", "ImmutableSet", "ImmutableMap",
    "ArrayList", "LinkedList", "HashSet", "LinkedHashSet", "TreeSet",
    "HashMap", "LinkedHashMap", "TreeMap", "ConcurrentHashMap",
}


def _is_collection_call(name: str, toks: List[Tok], open_idx: int) -> bool:
    if not name:
        return False
    last = name.split(".")[-1]
    if last in ("asList", "ofEntries"):
        return True
    if last == "copyOf":
        return True
    if last == "of":
        quals = name.split(".")[:-1]
        if not quals:
            return False
        return any(q in _CONTAINER_QUALIFIERS for q in quals)
    return False


def _is_array_literal(toks: List[Tok], i: int) -> bool:
    """`[` 是否为列表字面量（而非类型/下标方括号）。"""
    prev = _prev_significant(toks, i)
    if prev is None:
        return True
    if prev.type == "word":
        return prev.text in ("return", "new")
    return prev.type == "punct" and prev.text in ("=", "(", ",", "[", "{", ":", ";")


def _top_level_split(toks: List[Tok], start: int, end: int, sep=",") -> List[Tuple[int, int]]:
    """按顶层逗号拆分，返回各段 [s, e) 下标区间。"""
    ranges: List[Tuple[int, int]] = []
    depth = 0
    s = start
    for k in range(start, end):
        t = toks[k]
        if t.type == "punct" and t.text in _OPEN_SET:
            depth += 1
        elif t.type == "punct" and t.text in ("}", "]", ")"):
            depth -= 1
        elif t.type == "punct" and t.text == sep and depth == 0:
            ranges.append((s, k))
            s = k + 1
    if s < end:
        ranges.append((s, end))
    # 去除首尾空白
    cleaned: List[Tuple[int, int]] = []
    for a, b in ranges:
        while a < b and toks[a].type == "ws":
            a += 1
        while b > a and toks[b - 1].type == "ws":
            b -= 1
        if a < b:
            cleaned.append((a, b))
    return cleaned


def _find_top_level(toks: List[Tok], start: int, end: int, pred) -> List[int]:
    """返回顶层（不嵌套）且满足 pred 的 token 下标。"""
    out: List[int] = []
    depth = 0
    for k in range(start, end):
        t = toks[k]
        if t.type == "punct" and t.text in _OPEN_SET:
            depth += 1
        elif t.type == "punct" and t.text in ("}", "]", ")"):
            depth -= 1
        elif depth == 0 and pred(t, k):
            out.append(k)
    return out


def _classify_brace(toks: List[Tok], open_idx: int, end: int) -> str:
    """判断 {...} 是 'map' / 'list'(数组初始化) / 'block'。"""
    inner_start = open_idx + 1
    # 顶层出现分号 → 代码块
    if _find_top_level(toks, inner_start, end, lambda t, k: t.type == "punct" and t.text == ";"):
        return "block"
    for k in _find_top_level(toks, inner_start, end, lambda t, k: t.type == "punct" and t.text in (":", "=")):
        t = toks[k]
        prev = _prev_significant(toks, k)
        nxt = _next_significant(toks, k)
        if prev is None or nxt is None:
            continue
        if prev.type not in ("word", "string"):
            continue
        if t.text == ":" and (prev.text == ":" or (nxt.type == "punct" and nxt.text == ":")):
            continue  # :: 方法引用
        if t.text == "=" and (prev.text == "=" or (nxt.type == "punct" and nxt.text == "=")):
            continue  # == 比较
        return "map"
    prev = _prev_significant(toks, open_idx)
    if prev is not None and prev.type == "punct" and prev.text == "]":
        # 形如 new Type[]{...}
        return "list"
    return "block"


# ---------------------------------------------------------------- 渲染

def _collapse_ws(text: str) -> str:
    """将元素内部空白压缩为单个空格（字符串/注释内容不受影响）。"""
    try:
        toks = tokenize(text)
    except FormatError:
        return text
    out: List[str] = []
    prev_punct = False
    for t in toks:
        if t.type == "ws":
            prev_punct = False
            continue
        if t.type == "comment":
            if out and not prev_punct:
                out.append(" ")
            out.append(t.text)
            prev_punct = False
            continue
        if t.type == "punct":
            if out and not prev_punct and t.text not in (",", ";", ")", "]", "}", ".", ":", "(", "[", "{"):
                out.append(" ")
            out.append(t.text)
            prev_punct = True
            continue
        if out and not prev_punct:
            out.append(" ")
        out.append(t.text)
        prev_punct = False
    return "".join(out)


def _match_call_name(toks: List[Tok], k: int, j: int) -> Tuple[str, Optional[int]]:
    """从 word 下标 k 向前匹配容器调用名，返回 (name, '(' 下标) 或 ("", None)。"""
    parts: List[str] = []
    i = k
    seen = False
    while i < j and len(parts) <= 4:
        t = toks[i]
        if t.type == "ws" or t.type == "comment":
            i += 1
            continue
        if t.type == "word":
            parts.append(t.text)
            seen = True
            i += 1
            continue
        if t.type == "punct" and t.text == "." and seen:
            i += 1
            continue
        if t.type == "punct" and t.text == "(" and seen:
            return ".".join(parts), i
        break
    return "", None


def _render_stream(toks: List[Tok], i: int, j: int, cfg: JavaConfig, depth: int) -> str:
    out: List[str] = []
    k = i
    while k < j:
        t = toks[k]
        if t.type == "word":
            # 前瞻：容器调用名（如 Arrays.asList / List.of）
            name, open_idx = _match_call_name(toks, k, j)
            if name and _is_collection_call(name, toks, open_idx):
                end = _match(toks, open_idx, "(", ")")
                out.append(_render_call(toks, open_idx, end, name, cfg, depth))
                k = end + 1
                continue
        if t.type == "punct":
            if t.text == "(":
                end = _match(toks, k, "(", ")")
                out.append("(")
                out.append(_render_stream(toks, k + 1, end, cfg, depth))
                out.append(")")
                k = end + 1
                continue
            if t.text == "[":
                end = _match(toks, k, "[", "]")
                if _is_array_literal(toks, k):
                    out.append(_render_bracket(toks, k, end, cfg, depth))
                else:
                    out.append("[")
                    out.append(_render_stream(toks, k + 1, end, cfg, depth))
                    out.append("]")
                k = end + 1
                continue
            if t.text == "{":
                end = _match(toks, k, "{", "}")
                kind = _classify_brace(toks, k, end)
                if kind == "map":
                    out.append(_render_map(toks, k, end, cfg, depth))
                elif kind == "list":
                    out.append(_render_brace_list(toks, k, end, cfg, depth))
                else:
                    out.append("{")
                    out.append(_render_stream(toks, k + 1, end, cfg, depth))
                    out.append("}")
                k = end + 1
                continue
        out.append(t.text)
        k += 1
    return "".join(out)


def _should_compact(n_elems: int, cfg: JavaConfig, depth: int, elems: Optional[List[str]] = None) -> bool:
    if cfg.max_nesting and depth >= cfg.max_nesting:
        return True
    if cfg.separator == "comma":
        return True
    # 单个元素且本身为多行（嵌套集合）时保持多行
    if n_elems <= 1:
        if elems is None:
            return True
        return not any("\n" in e for e in elems)
    return False


def _render_elements(toks: List[Tok], start: int, end: int, cfg: JavaConfig, depth: int) -> List[str]:
    parts = _top_level_split(toks, start, end)
    if not parts:
        return []
    out: List[str] = []
    for a, b in parts:
        r = _render_stream(toks, a, b, cfg, depth + 1)
        if "\n" in r:
            out.append(r)
        else:
            out.append(_collapse_ws(r))
    return out


def _join_multiline(elems: List[str], cfg: JavaConfig, depth: int,
                    prefix: str, suffix: str) -> str:
    if not elems:
        return prefix + suffix
    if _should_compact(len(elems), cfg, depth, elems):
        return prefix + ", ".join(elems) + suffix
    ind = cfg.indent
    body = ",\n".join(ind * (depth + 1) + e for e in elems)
    return prefix + "\n" + body + "\n" + ind * depth + suffix


def _render_call(toks: List[Tok], open_idx: int, close_idx: int,
                 name: str, cfg: JavaConfig, depth: int) -> str:
    """渲染 List.of(...) 类容器调用。

    head 只取 `(` 紧邻的调用名 token（word / '.'），避免与主循环已输出的内容重复。
    """
    seg_start = open_idx
    k = open_idx - 1
    while k >= 0:
        t = toks[k]
        if t.type == "ws" or t.type == "comment":
            k -= 1
            continue
        if t.type == "word" or (t.type == "punct" and t.text == "."):
            k -= 1
            continue
        break
    seg_start = k + 1
    while seg_start < open_idx and toks[seg_start].type in ("ws", "comment"):
        seg_start += 1
    head = "".join(t.text for t in toks[seg_start:open_idx]).rstrip()
    elems = _render_elements(toks, open_idx + 1, close_idx, cfg, depth)
    is_map = name.split(".")[-1] == "of" and any(
        q in ("Map", "ImmutableMap", "EnumMap", "HashMap", "LinkedHashMap", "TreeMap", "ConcurrentHashMap")
        for q in name.split(".")[:-1]
    )
    if is_map and len(elems) > 1 and len(elems) % 2 == 0:
        pairs = [elems[i] + ", " + elems[i + 1] for i in range(0, len(elems), 2)]
        return _join_multiline(pairs, cfg, depth, head + "(", ")")
    return _join_multiline(elems, cfg, depth, head + "(", ")")


def _render_bracket(toks: List[Tok], open_idx: int, close_idx: int,
                    cfg: JavaConfig, depth: int) -> str:
    elems = _render_elements(toks, open_idx + 1, close_idx, cfg, depth)
    return _join_multiline(elems, cfg, depth, "[", "]")


def _render_brace_list(toks: List[Tok], open_idx: int, close_idx: int,
                       cfg: JavaConfig, depth: int) -> str:
    elems = _render_elements(toks, open_idx + 1, close_idx, cfg, depth)
    return _join_multiline(elems, cfg, depth, "{", "}")


def _render_map(toks: List[Tok], open_idx: int, close_idx: int,
                cfg: JavaConfig, depth: int) -> str:
    """渲染键值对形式的 {...}，支持分隔符对齐。

    条目结构：(key, sep, value)；sep 为 ':' 或 '='；非键值对条目为 (text, None, None)。
    """
    start, end = open_idx + 1, close_idx
    entries: List[Tuple[str, Optional[str], Optional[str]]] = []
    for a, b in _top_level_split(toks, start, end):
        sep_idx = None
        for k in _find_top_level(toks, a, b, lambda t, k: t.type == "punct" and t.text in (":", "=")):
            prev = _prev_significant(toks, k)
            nxt = _next_significant(toks, k)
            if prev is None or nxt is None:
                continue
            if prev.type not in ("word", "string"):
                continue
            if toks[k].text == ":" and (prev.text == ":" or (nxt.type == "punct" and nxt.text == ":")):
                continue
            if toks[k].text == "=" and (prev.text == "=" or (nxt.type == "punct" and nxt.text == "=")):
                continue
            sep_idx = k
            break
        if sep_idx is None:
            entries.append((_collapse_ws(_render_stream(toks, a, b, cfg, depth + 1)), None, None))
        else:
            key = _collapse_ws(_render_stream(toks, a, sep_idx, cfg, depth + 1))
            val = _collapse_ws(_render_stream(toks, sep_idx + 1, b, cfg, depth + 1))
            entries.append((key, toks[sep_idx].text, val))
    if not entries:
        return "{}"
    compact_texts = [k if v is None else f"{k} {s} {v}" for k, s, v in entries]
    if _should_compact(len(entries), cfg, depth, compact_texts):
        if all(v is not None for _, v, _ in entries):
            return "{" + ", ".join(f"{k} {s} {v}" for k, s, v in entries) + "}"
        return "{" + ", ".join(k for k, _, _ in entries) + "}"
    ind = cfg.indent
    keys = [k for k, _, _ in entries]
    max_key = max(len(k) for k in keys) if cfg.align_map_values else 0
    lines = []
    for idx, (k, s, v) in enumerate(entries):
        pad = ind * (depth + 1)
        if v is None:
            line = pad + k
        elif cfg.align_map_values:
            line = pad + k.ljust(max_key) + " " + s + " " + v
        else:
            line = pad + k + " " + s + " " + v
        if idx < len(entries) - 1:
            line += ","
        lines.append(line)
    return "{\n" + "\n".join(lines) + "\n" + ind * depth + "}"


def format_java(text: str, cfg: Optional[JavaConfig] = None) -> str:
    """格式化 Java 集合代码。失败抛出 FormatError。"""
    cfg = cfg or JavaConfig()
    if not text.strip():
        raise FormatError("内容为空")
    try:
        toks = tokenize(text)
    except FormatError as exc:
        raise FormatError(f"Java 解析失败: {exc}") from exc
    out = _render_stream(toks, 0, len(toks), cfg, 0)
    if out != text:
        return out.rstrip() + "\n"
    return text
