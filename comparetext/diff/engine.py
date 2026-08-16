"""差异计算引擎。

行级匹配使用 difflib.SequenceMatcher（autojunk=False 保证正确性），
被修改的行再通过 diff-match-patch 计算字符级差异，并做语义清理。
"""

from __future__ import annotations

import difflib
import re
from typing import List, Optional, Tuple

from .model import CharOp, DiffBlock, DiffResult, Line

try:  # diff-match-patch 为可选依赖，缺失时退化为整行替换
    import diff_match_patch as _dmp_module
except ImportError:  # pragma: no cover
    _dmp_module = None


class IgnoreOptions:
    """对比忽略规则。"""

    __slots__ = ("ignore_whitespace", "ignore_case", "ignore_blank_lines")

    def __init__(
        self,
        ignore_whitespace: bool = False,
        ignore_case: bool = False,
        ignore_blank_lines: bool = False,
    ):
        self.ignore_whitespace = ignore_whitespace
        self.ignore_case = ignore_case
        self.ignore_blank_lines = ignore_blank_lines

    @property
    def any(self) -> bool:
        return self.ignore_whitespace or self.ignore_case or self.ignore_blank_lines


_WS_RE = re.compile(r"\s+")

#: JSON 键值对单行启发式：可选 { 前缀，键值对，可选逗号/} 后缀
_JSON_KV_RE = re.compile(
    r'^\s*(?:\{\s*)?"([^"]+)"\s*:\s*(.*?)\s*(?:,)?\s*(?:\})?\s*$',
    re.DOTALL,
)


def _semantic_status(l_text: str, r_text: str) -> str:
    """对一对被修改的行做语义分类（JSON 键名/值改动）。

    返回 'replace_key'（键名改变）、'replace_value'（仅值改变）或 'replace'。
    仅当两侧都像单行 JSON 键值对时生效，否则退回普通 replace。
    """
    ml = _JSON_KV_RE.match(l_text)
    mr = _JSON_KV_RE.match(r_text)
    if ml and mr:
        l_key, l_val = ml.group(1).strip(), ml.group(2).strip()
        r_key, r_val = mr.group(1).strip(), mr.group(2).strip()
        if l_key != r_key:
            return "replace_key"
        if l_val != r_val:
            return "replace_value"
    return "replace"


def _normalize(line: str, opts: IgnoreOptions) -> str:
    if opts.ignore_whitespace:
        # 忽略所有空白差异：删除全部空白字符再比较
        line = _WS_RE.sub("", line)
    if opts.ignore_case:
        line = line.lower()
    return line


def split_lines(text: str) -> List[str]:
    """按行拆分文本（兼容 CRLF / CR / LF），不保留行尾换行符。"""
    if not text:
        return []
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def _char_ops(a: str, b: str) -> Tuple[List[CharOp], List[CharOp]]:
    """对一对被修改的行计算字符级差异，返回 (左侧 ops, 右侧 ops)。"""
    if _dmp_module is None:
        left = [CharOp("-", a)] if a else []
        right = [CharOp("+", b)] if b else []
        return left, right
    dmp = _dmp_module.diff_match_patch()
    dmp.Diff_Timeout = 0.5
    try:
        diffs = dmp.diff_main(a, b)
        dmp.diff_cleanupSemantic(diffs)
    except Exception:  # 极长/异常输入保护
        diffs = [(-1, a), (1, b)]
    left_ops: List[CharOp] = []
    right_ops: List[CharOp] = []
    for tag, text in diffs:
        if not text:
            continue
        if tag == 0:
            left_ops.append(CharOp("=", text))
            right_ops.append(CharOp("=", text))
        elif tag == -1:
            left_ops.append(CharOp("-", text))
        else:
            right_ops.append(CharOp("+", text))
    return left_ops, right_ops


def compute_diff(
    left_text: str,
    right_text: str,
    opts: Optional[IgnoreOptions] = None,
) -> DiffResult:
    """计算 left_text 与 right_text 的差异。"""
    opts = opts or IgnoreOptions()
    left_lines = split_lines(left_text)
    right_lines = split_lines(right_text)

    if opts.any:
        left_norm = [_normalize(l, opts) for l in left_lines]
        right_norm = [_normalize(l, opts) for l in right_lines]
        matcher = difflib.SequenceMatcher(None, left_norm, right_norm, autojunk=False)
    else:
        matcher = difflib.SequenceMatcher(None, left_lines, right_lines, autojunk=False)

    result = DiffResult(left_text=left_text, right_text=right_text)
    left_view = result.left_view
    right_view = result.right_view
    blocks = result.blocks
    stats = {"changed_blocks": 0, "inserted": 0, "deleted": 0, "changed": 0}
    result.stats = stats

    def push_block(kind: str, l0: int, l1: int, r0: int, r1: int) -> None:
        blocks.append(DiffBlock(kind, l0, l1, r0, r1))

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            push_block("equal", len(left_view), len(left_view) + (i2 - i1),
                       len(right_view), len(right_view) + (j2 - j1))
            for i in range(i1, i2):
                left_view.append(Line(left_lines[i], "equal", i + 1))
            for j in range(j1, j2):
                right_view.append(Line(right_lines[j], "equal", j + 1))

        elif tag == "delete":
            if opts.ignore_blank_lines and all(not l.strip() for l in left_lines[i1:i2]):
                push_block("equal", len(left_view), len(left_view) + (i2 - i1),
                           len(right_view), len(right_view))
                for i in range(i1, i2):
                    left_view.append(Line(left_lines[i], "equal", i + 1))
            else:
                push_block("delete", len(left_view), len(left_view) + (i2 - i1),
                           len(right_view), len(right_view))
                stats["deleted"] += i2 - i1
                for i in range(i1, i2):
                    left_view.append(Line(left_lines[i], "delete", i + 1))

        elif tag == "insert":
            if opts.ignore_blank_lines and all(not l.strip() for l in right_lines[j1:j2]):
                push_block("equal", len(left_view), len(left_view),
                           len(right_view), len(right_view) + (j2 - j1))
                for j in range(j1, j2):
                    right_view.append(Line(right_lines[j], "equal", j + 1))
            else:
                push_block("insert", len(left_view), len(left_view),
                           len(right_view), len(right_view) + (j2 - j1))
                stats["inserted"] += j2 - j1
                for j in range(j1, j2):
                    right_view.append(Line(right_lines[j], "insert", j + 1))

        else:  # replace：先在块内做行级子对齐，再对成对行做字符级差异
            ln = left_lines[i1:i2]
            rn = right_lines[j1:j2]
            sub = difflib.SequenceMatcher(None, ln, rn, autojunk=False)
            for stag, si1, si2, sj1, sj2 in sub.get_opcodes():
                if stag == "equal":
                    push_block("equal", len(left_view), len(left_view) + (si2 - si1),
                               len(right_view), len(right_view) + (sj2 - sj1))
                    for k in range(si1, si2):
                        left_view.append(Line(ln[k], "equal", i1 + k + 1))
                    for k in range(sj1, sj2):
                        right_view.append(Line(rn[k], "equal", j1 + k + 1))
                elif stag == "delete":
                    push_block("delete", len(left_view), len(left_view) + (si2 - si1),
                               len(right_view), len(right_view))
                    stats["deleted"] += si2 - si1
                    for k in range(si1, si2):
                        left_view.append(Line(ln[k], "delete", i1 + k + 1))
                elif stag == "insert":
                    push_block("insert", len(left_view), len(left_view),
                               len(right_view), len(right_view) + (sj2 - sj1))
                    stats["inserted"] += sj2 - sj1
                    for k in range(sj1, sj2):
                        right_view.append(Line(rn[k], "insert", j1 + k + 1))
                else:
                    n_l = si2 - si1
                    n_r = sj2 - sj1
                    l0 = len(left_view)
                    r0 = len(right_view)
                    for k in range(n_l):
                        l_text = ln[si1 + k]
                        r_text = rn[sj1 + k] if k < n_r else None
                        if r_text is None:
                            left_view.append(Line(l_text, "delete", i1 + si1 + k + 1))
                            stats["deleted"] += 1
                        else:
                            lo, ro = _char_ops(l_text, r_text)
                            status = _semantic_status(l_text, r_text)
                            left_view.append(Line(l_text, status, i1 + si1 + k + 1, lo))
                            right_view.append(Line(r_text, status, j1 + sj1 + k + 1, ro))
                            stats["changed"] += 1
                    for k in range(n_l, n_r):
                        right_view.append(Line(rn[sj1 + k], "insert", j1 + sj1 + k + 1))
                        stats["inserted"] += 1
                    push_block("replace", l0, len(left_view), r0, len(right_view))

    stats["changed_blocks"] = sum(1 for b in blocks if b.is_change)
    return result


def find_block(blocks: List[DiffBlock], side: str, line_index: int) -> Optional[DiffBlock]:
    """在 blocks 中查找包含指定行（0-based 索引）的块。side: 'left' | 'right'。"""
    for b in blocks:
        if side == "left":
            if b.left_start <= line_index < b.left_end:
                return b
        else:
            if b.right_start <= line_index < b.right_end:
                return b
    return None
