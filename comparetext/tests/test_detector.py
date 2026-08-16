"""格式自动识别与统一入口测试。"""

from comparetext.format import FormatConfig, detect_format, format_text


def test_detect_json_object():
    assert detect_format('{"a":1}') == "json"


def test_detect_json_array():
    assert detect_format("[1,2,3]") == "json"


def test_detect_json5():
    assert detect_format("{'a': 1,}") == "json"


def test_detect_sql():
    assert detect_format("select * from t where id=1") == "sql"
    assert detect_format("  SELECT a FROM b") == "sql"
    assert detect_format("insert into t values (1)") == "sql"


def test_detect_java():
    assert detect_format('Arrays.asList("a","b")') == "java"
    assert detect_format('List.of(1, 2)') == "java"
    assert detect_format('Map.of("k","v")') == "java"


def test_detect_java_eq_map():
    assert detect_format("{a=1, b=2}") == "java"


def test_detect_none():
    assert detect_format("hello world") is None
    assert detect_format("") is None


def test_format_text_auto_json():
    res = format_text('{"a":1}', "auto")
    assert res.ok and res.used == "json"
    assert '"a": 1' in res.text


def test_format_text_auto_none():
    res = format_text("plain text", "auto")
    assert res.ok and res.used is None and res.text == "plain text"


def test_format_text_error_keeps_original():
    res = format_text("{bad", "json")
    assert not res.ok and res.error
    assert res.text == "{bad"


def test_format_text_none():
    res = format_text('{"a":1}', "none")
    assert res.text == '{"a":1}'


def test_format_config_defaults():
    cfg = FormatConfig()
    assert cfg.json_indent == "  "
    assert cfg.sql_keyword_case == "upper"
    assert cfg.max_nesting == 5
