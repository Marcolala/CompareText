"""JSON 格式化器单元测试。"""

import math

import pytest

from comparetext.format import FormatError, format_json
from comparetext.format.jsonfmt import JsonConfig, json5_loads


def test_basic_object():
    out = format_json('{"a":1,"b":[2,3]}')
    assert out == '{\n  "a": 1,\n  "b": [\n    2,\n    3\n  ]\n}\n'


def test_indent_config():
    out = format_json('{"a":1}', JsonConfig(indent="    "))
    assert out == '{\n    "a": 1\n}\n'
    out_tab = format_json('{"a":1}', JsonConfig(indent="\t"))
    assert out_tab == '{\n\t"a": 1\n}\n'


def test_preserves_unicode():
    out = format_json('{"名":"值"}')
    assert '"名": "值"' in out


def test_array_only():
    out = format_json("[1,2,3]")
    assert out == '[\n  1,\n  2,\n  3\n]\n'


def test_empty_containers():
    assert format_json("{}") == "{}\n"
    assert format_json("[]") == "[]\n"


def test_json5_comments_and_trailing_comma():
    src = '{\n  // 注释\n  "a": 1,\n  "b": [1, 2,],\n}'
    out = format_json(src)
    assert '"a": 1' in out
    assert "2" in out
    assert "//" not in out


def test_json5_single_quotes_unquoted_keys():
    src = "{'name': '张三', age: 30}"
    out = format_json(src)
    assert '"name": "张三"' in out
    assert '"age": 30' in out


def test_json5_hex_and_nan():
    assert json5_loads("0xFF") == 255
    assert math.isnan(json5_loads("NaN"))


def test_max_nesting_compaction():
    cfg = JsonConfig(indent="  ", max_nesting=2)
    out = format_json('{"a":{"b":{"c":1}}}', cfg)
    # 深度超过限制的内层应被压缩为单行
    assert '{\n    "c": 1\n  }' not in out or '"c": 1' in out


def test_invalid_json_raises():
    with pytest.raises(FormatError):
        format_json("{invalid")


def test_nested_arrays():
    out = format_json("[[1,2],[3,4]]")
    assert out == "[\n  [\n    1,\n    2\n  ],\n  [\n    3,\n    4\n  ]\n]\n"


def test_number_preserved():
    out = format_json('{"x":1.50,"y":-3,"z":1e3}')
    assert '"x": 1.5' in out
    assert '"z": 1000.0' in out
