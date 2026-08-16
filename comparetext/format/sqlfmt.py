"""SQL 格式化：基于 sqlparse，支持关键字大小写与两种缩进风格。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

import sqlparse

from .jsonfmt import FormatError


@dataclass
class SqlConfig:
    keyword_case: str = "upper"     # 'upper' | 'lower'
    indent_style: str = "clause"    # 'clause'(缩进子句) | 'condition'(缩进条件/对齐)


def _drop_blank_lines(text: str) -> str:
    """去除 sqlparse reindent_aligned 在子句间产生的空行。"""
    out = []
    for line in text.splitlines():
        if line.strip():
            out.append(line)
    return "\n".join(out)


def format_sql(text: str, cfg: Optional[SqlConfig] = None) -> str:
    """格式化 SQL 语句。失败抛出 FormatError。"""
    cfg = cfg or SqlConfig()
    if not text.strip():
        raise FormatError("内容为空")
    kwargs: dict = {
        "reindent": True,
        "indent_width": 4,
        "keyword_case": cfg.keyword_case,
        "strip_comments": False,
        "use_space_around_operators": True,
        "strip_whitespace": True,
        "reindent_aligned": cfg.indent_style == "condition",
    }
    try:
        out = sqlparse.format(text, **kwargs)
    except Exception as exc:  # pragma: no cover
        raise FormatError(f"SQL 解析失败: {exc}") from exc
    out = out.strip()
    if cfg.indent_style == "condition":
        out = _drop_blank_lines(out)
    if not out:
        raise FormatError("SQL 格式化后为空")
    return out + "\n"
