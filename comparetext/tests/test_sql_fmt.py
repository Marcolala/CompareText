"""SQL 格式化器单元测试。"""

import pytest

from comparetext.format import FormatError, format_sql
from comparetext.format.sqlfmt import SqlConfig


def test_keyword_upper_and_clauses():
    out = format_sql("select a,b from t where id=1")
    assert out.upper().startswith("SELECT")
    assert "FROM" in out.upper()
    assert "WHERE" in out.upper()


def test_keyword_lower():
    out = format_sql("SELECT a FROM t", SqlConfig(keyword_case="lower"))
    assert out.startswith("select")


def test_condition_aligned_style():
    cfg = SqlConfig(keyword_case="upper", indent_style="condition")
    out = format_sql("select * from t where a=1 and b=2 or c=3", cfg)
    assert "AND" in out.upper() and "OR" in out.upper()
    assert out.count("\n") >= 3


def test_invalid_sql_raises():
    with pytest.raises(FormatError):
        format_sql("   ")


def test_insert_statement():
    out = format_sql("insert into t(a,b) values(1,2)")
    assert "INSERT" in out.upper()
    assert "VALUES" in out.upper()
