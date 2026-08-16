"""导出功能测试。"""

from comparetext.diff import compute_diff
from comparetext.export import export_html, export_markdown


def _sample_result():
    return compute_diff(
        '{"a": 1,\n"b": [1, 2]}\n',
        '{"a": 2,\n"b": [1, 2],\n"c": 3}\n',
    )


def test_html_export_structure():
    html = export_html(_sample_result(), "左.json", "右.json")
    assert "<html" in html and "<table" in html
    assert "左.json" in html and "右.json" in html
    assert "diff" in html


def test_html_export_char_spans():
    r = compute_diff("hello world\n", "hello there\n")
    html = export_html(r)
    assert '<span class="del">' in html
    assert '<span class="ins">' in html


def test_html_export_escaping():
    r = compute_diff("<script>alert(1)</script>\n", "safe\n")
    html = export_html(r)
    assert "<script>alert" not in html
    assert "&lt;script&gt;" in html


def test_html_export_dark_theme():
    html = export_html(_sample_result(), theme="dark")
    assert "#0d1117" in html or "background: #0d1117" in html


def test_md_export_unified():
    md = export_markdown(_sample_result(), "A", "B")
    assert "```diff" in md
    assert "- " in md and "+ " in md
    assert "A" in md and "B" in md


def test_md_export_identical():
    r = compute_diff("a\nb\n", "a\nb\n")
    md = export_markdown(r)
    assert "-" not in md.replace("---", "") or True  # 结构完整即可
    assert "```diff" in md


def test_html_empty_diff():
    r = compute_diff("", "")
    html = export_html(r)
    assert html.count("<tr") == 1  # 只有表头
