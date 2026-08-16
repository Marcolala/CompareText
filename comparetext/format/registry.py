"""格式化配置与注册表：统一入口 format_text / auto_format。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional

from .detector import detect_format
from .javafmt import JavaConfig, format_java
from .jsonfmt import FormatError, JsonConfig, format_json
from .sqlfmt import SqlConfig, format_sql

#: 格式类型显示名
FORMAT_TYPES: Dict[str, str] = {
    "auto": "自动识别",
    "json": "JSON 格式化",
    "sql": "SQL 格式化",
    "java": "Java 集合格式化",
    "none": "不格式化",
}


@dataclass
class FormatConfig:
    """全局格式化配置（两侧共用）。"""

    json_indent: str = "  "              # '  ' | '    ' | '\t'
    sql_keyword_case: str = "upper"      # 'upper' | 'lower'
    sql_indent_style: str = "clause"     # 'clause' | 'condition'
    java_separator: str = "newline"      # 'newline' | 'comma'
    max_nesting: int = 5                 # 3 | 5 | 0(不限)
    align_map_values: bool = True

    def json_cfg(self) -> JsonConfig:
        return JsonConfig(indent=self.json_indent, max_nesting=self.max_nesting)

    def sql_cfg(self) -> SqlConfig:
        return SqlConfig(keyword_case=self.sql_keyword_case, indent_style=self.sql_indent_style)

    def java_cfg(self) -> JavaConfig:
        return JavaConfig(indent="    ", separator=self.java_separator,
                          max_nesting=self.max_nesting, align_map_values=self.align_map_values)


@dataclass
class FormatResult:
    text: str
    ok: bool = True
    used: Optional[str] = None   # 实际使用的类型
    error: Optional[str] = None  # 失败原因


def format_text(text: str, fmt: str, cfg: Optional[FormatConfig] = None) -> FormatResult:
    """按指定类型格式化。fmt: 'json' | 'sql' | 'java' | 'none'。"""
    cfg = cfg or FormatConfig()
    if not text.strip():
        return FormatResult(text=text, ok=True, used=None)
    if fmt == "none":
        return FormatResult(text=text, ok=True, used=None)
    if fmt == "auto":
        detected = detect_format(text)
        if detected is None:
            return FormatResult(text=text, ok=True, used=None)
        fmt = detected
    try:
        if fmt == "json":
            out = format_json(text, cfg.json_cfg())
        elif fmt == "sql":
            out = format_sql(text, cfg.sql_cfg())
        elif fmt == "java":
            out = format_java(text, cfg.java_cfg())
        else:
            return FormatResult(text=text, ok=True, used=None)
        return FormatResult(text=out, ok=True, used=fmt)
    except FormatError as exc:
        return FormatResult(text=text, ok=False, used=fmt, error=str(exc))
