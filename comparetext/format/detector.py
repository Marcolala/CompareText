"""格式自动识别：根据内容特征匹配 JSON / SQL / Java 集合。"""

from __future__ import annotations

import json
import re
from typing import Optional, Sequence

from .jsonfmt import json5_loads

_SQL_RE = re.compile(
    r"^\s*(?:SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|MERGE|WITH|TRUNCATE|REPLACE)\b",
    re.IGNORECASE,
)
_JAVA_CALL_RE = re.compile(
    r"\b(?:Arrays\.asList|List\.of|Set\.of|Map\.of|Map\.ofEntries|"
    r"(?:ImmutableList|ImmutableSet|ImmutableMap|Stream)\.of|copyOf)\s*\(",
    re.IGNORECASE,
)
_JAVA_MAP_EQ_RE = re.compile(r"\{[^{}]*[A-Za-z_$][\w$]*\s*=\s*[^\s=}][^}]*}")


def detect_format(text: str, formats: Sequence[str] = ("json", "sql", "java")) -> Optional[str]:
    """检测文本最可能的格式化类型，返回 'json' | 'sql' | 'java' | None。"""
    if not text:
        return None
    stripped = text.lstrip("\ufeff \t\r\n")
    if not stripped:
        return None

    first = stripped[0]

    # JSON：以 { 或 [ 开头且可解析
    if "json" in formats and first in "{[":
        if _looks_like_json(stripped):
            return "json"

    # SQL：以关键字开头
    if "sql" in formats and _SQL_RE.match(stripped):
        return "sql"

    # Java 集合：容器调用
    if "java" in formats and _JAVA_CALL_RE.search(stripped):
        return "java"

    # Java Map 风格 {k=v, ...}（非 JSON）
    if "java" in formats and _JAVA_MAP_EQ_RE.match(stripped):
        return "java"

    return None


def _looks_like_json(text: str) -> bool:
    try:
        json.loads(text)
        return True
    except Exception:
        pass
    try:
        json5_loads(text)
        return True
    except Exception:
        return False
