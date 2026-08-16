"""Java 集合格式化器单元测试。"""

import pytest

from comparetext.format import FormatError, format_java
from comparetext.format.javafmt import JavaConfig


def test_arrays_aslist():
    out = format_java('Arrays.asList("a", "b", "c")')
    assert out == 'Arrays.asList(\n    "a",\n    "b",\n    "c"\n)\n'


def test_aslist_assignment():
    src = 'List<String> list = Arrays.asList("a", "b");'
    out = format_java(src)
    assert 'List<String> list = Arrays.asList(' in out
    assert '    "a",' in out
    assert '    "b"' in out


def test_map_of_pairs():
    out = format_java('Map.of("k1", "v1", "k2", "v2")')
    assert 'Map.of(\n    "k1", "v1",\n    "k2", "v2"\n)' in out


def test_map_literal_colon():
    out = format_java('{"k1":"v1","k2":"v2"}')
    assert out == '{\n    "k1" : "v1",\n    "k2" : "v2"\n}\n'


def test_map_literal_alignment():
    cfg = JavaConfig(align_map_values=True)
    out = format_java('{"a":1,"longKey":2}', cfg)
    lines = out.splitlines()
    assert lines[1].index(":") == lines[2].index(":")  # 冒号对齐


def test_array_initializer():
    out = format_java("new int[]{1,2,3}")
    assert "new int[]{" in out
    assert "    1," in out
    assert "    3" in out


def test_nested_lists():
    out = format_java("[[1,2],[3,4]]")
    assert out == "[\n    [\n        1,\n        2\n    ],\n    [\n        3,\n        4\n    ]\n]\n"


def test_comma_separator_config():
    cfg = JavaConfig(separator="comma")
    out = format_java('Arrays.asList("a", "b", "c")', cfg)
    assert out == 'Arrays.asList("a", "b", "c")'


def test_non_collection_code_unchanged():
    src = "public class A { public int add(int x, int y) { return x + y; } }"
    assert format_java(src) == src


def test_code_block_not_mangled():
    src = "void f() { int x = 1; int y = 2; }"
    out = format_java(src)
    assert out == src


def test_empty_collection():
    # 无内容可排布：输出与输入一致（不强制补换行）
    out = format_java("Arrays.asList()")
    assert out == "Arrays.asList()"


def test_single_element_inline():
    out = format_java('Arrays.asList("only")')
    assert out == 'Arrays.asList("only")'


def test_list_of():
    out = format_java('List.of("a", "b")')
    assert 'List.of(\n    "a",\n    "b"\n)' in out


def test_optional_of_untouched():
    out = format_java('Optional.of("x")')
    assert out == 'Optional.of("x")'


def test_nested_in_call():
    out = format_java('Map.of("k", List.of(1, 2))')
    assert out == 'Map.of(\n    "k", List.of(\n        1,\n        2\n    )\n)\n'


def test_broken_brackets_raise():
    with pytest.raises(FormatError):
        format_java("List.of(1, 2")
