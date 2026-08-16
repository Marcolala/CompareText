"""差异引擎单元测试。"""

from comparetext.diff import IgnoreOptions, compute_diff, find_block, split_lines


def test_split_lines_basic():
    assert split_lines("a\nb\n") == ["a", "b"]
    assert split_lines("a\r\nb\r\n") == ["a", "b"]
    assert split_lines("a\nb") == ["a", "b"]
    assert split_lines("") == []
    assert split_lines("a\n\n") == ["a", ""]


def test_identical_texts():
    r = compute_diff("a\nb\nc\n", "a\nb\nc\n")
    assert len(r.blocks) == 1
    assert r.blocks[0].kind == "equal"
    assert r.stats["changed_blocks"] == 0
    assert len(r.left_view) == 3 and len(r.right_view) == 3
    assert all(l.status == "equal" for l in r.left_view)


def test_insert_block():
    r = compute_diff("a\nc\n", "a\nb\nc\n")
    assert r.stats["inserted"] == 1
    ins = [l for l in r.right_view if l.status == "insert"]
    assert len(ins) == 1 and ins[0].text == "b"


def test_delete_block():
    r = compute_diff("a\nb\nc\n", "a\nc\n")
    assert r.stats["deleted"] == 1
    dels = [l for l in r.left_view if l.status == "delete"]
    assert len(dels) == 1 and dels[0].text == "b"


def test_replace_with_char_ops():
    r = compute_diff("hello world\n", "hello there\n")
    replaced_l = [l for l in r.left_view if l.status == "replace"]
    replaced_r = [l for l in r.right_view if l.status == "replace"]
    assert len(replaced_l) == 1 and len(replaced_r) == 1
    # 字符级 ops 应包含公共前缀 "hello "
    left_ops = replaced_l[0].char_ops
    right_ops = replaced_r[0].char_ops
    assert left_ops and right_ops
    assert any(op.tag == "-" for op in left_ops)   # "world" 被删除
    assert any(op.tag == "+" for op in right_ops)  # "there" 被插入
    # 重新拼接应还原原文
    assert "".join(op.text for op in left_ops) == "hello world"
    assert "".join(op.text for op in right_ops) == "hello there"


def test_ignore_whitespace():
    r = compute_diff("a = 1\nb = 2\n", "a=1\nb=2\n", IgnoreOptions(ignore_whitespace=True))
    assert r.stats["changed_blocks"] == 0


def test_ignore_case():
    r = compute_diff("SELECT *\n", "select *\n", IgnoreOptions(ignore_case=True))
    assert r.stats["changed_blocks"] == 0


def test_ignore_blank_lines():
    r = compute_diff("a\n\nb\n", "a\nb\n", IgnoreOptions(ignore_blank_lines=True))
    assert r.stats["changed_blocks"] == 0


def test_empty_vs_content():
    r = compute_diff("", "a\nb\n")
    assert r.stats["inserted"] == 2
    assert len(r.left_view) == 0 and len(r.right_view) == 2


def test_blocks_ranges_consistent():
    r = compute_diff("l1\nl2\nl3\n", "l1\nX\nl3\n")
    # 左视图行数与左文本一致
    assert len(r.left_view) == 3
    assert len(r.right_view) == 3
    # 所有块覆盖完整
    assert r.blocks[0].kind == "equal"
    assert any(b.kind == "replace" for b in r.blocks)
    # 块区间与视图大小衔接
    assert r.blocks[-1].left_end == len(r.left_view)
    assert r.blocks[-1].right_end == len(r.right_view)


def test_find_block():
    r = compute_diff("a\nb\nc\n", "a\nX\nc\n")
    block = find_block(r.blocks, "left", 1)
    assert block is not None and block.kind == "replace"
    assert find_block(r.blocks, "left", 0).kind == "equal"
    assert find_block(r.blocks, "left", 99) is None


def test_large_diff_smoke():
    """10 万行级冒烟：性能不至于太差且结果正确。"""
    import time

    left = "".join(f"line {i}\n" for i in range(100_000))
    right = "".join(f"line {i}\n" for i in range(100_000))
    t0 = time.perf_counter()
    r = compute_diff(left, right)
    dt = time.perf_counter() - t0
    assert r.stats["changed_blocks"] == 0
    assert dt < 15, f"identical 100k lines took {dt:.2f}s"

    right = "".join(f"line {i}\n" if i != 50_000 else "line CHANGED\n" for i in range(100_000))
    t0 = time.perf_counter()
    r = compute_diff(left, right)
    dt = time.perf_counter() - t0
    assert r.stats["changed"] == 1
    assert dt < 15, f"1-line change in 100k took {dt:.2f}s"


def test_multiline_replace_char_ops_pairing():
    r = compute_diff("a\nb\nc\n", "a\nb2\nc\n")
    reps = [l for l in r.left_view if l.status == "replace"]
    assert len(reps) == 1
    assert "".join(o.text for o in reps[0].char_ops) == "b"


def test_semantic_key_change_status():
    r = compute_diff('{"name": "Alice"}\n', '{"age": 18}\n')
    left = r.left_view[0]
    assert left.status == "replace_key"
    assert r.right_view[0].status == "replace_key"


def test_semantic_value_change_status():
    r = compute_diff('{"name": "Alice"}\n', '{"name": "Bob"}\n')
    assert r.left_view[0].status == "replace_value"
    assert r.right_view[0].status == "replace_value"


def test_semantic_fallback_plain_text():
    r = compute_diff("hello world\n", "hello there\n")
    assert r.left_view[0].status == "replace"
