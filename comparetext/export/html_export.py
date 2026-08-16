"""HTML 差异报告导出（纯 Python，无 Qt 依赖）。"""

from __future__ import annotations

import html as _html
from typing import List

from comparetext.diff import DiffResult

_LIGHT_CSS = """
body { font-family: Consolas, 'Courier New', monospace; margin: 24px; color: #1f2328; background: #fff; }
h1 { font-size: 20px; }
.meta { color: #57606a; margin-bottom: 16px; }
table.diff { border-collapse: collapse; width: 100%; font-size: 13px; }
table.diff td, table.diff th { border: 1px solid #d0d7de; padding: 2px 8px; vertical-align: top; white-space: pre; }
table.diff th { background: #f6f8fa; position: sticky; top: 0; }
.ln { color: #8c959f; text-align: right; user-select: none; width: 1%; min-width: 42px; }
tr.eq td.content { color: #1f2328; }
tr.del td.content { background: #ffe9e9; }
tr.ins td.content { background: #e6ffec; }
tr.rep td.content { background: #fff8c5; }
span.del { background: #ffb3b3; border-radius: 2px; }
span.ins { background: #9fe8a8; border-radius: 2px; }
"""

_DARK_CSS = """
body { font-family: Consolas, 'Courier New', monospace; margin: 24px; color: #e6edf3; background: #0d1117; }
h1 { font-size: 20px; }
.meta { color: #8b949e; margin-bottom: 16px; }
table.diff { border-collapse: collapse; width: 100%; font-size: 13px; }
table.diff td, table.diff th { border: 1px solid #30363d; padding: 2px 8px; vertical-align: top; white-space: pre; }
table.diff th { background: #161b22; position: sticky; top: 0; }
.ln { color: #6e7681; text-align: right; user-select: none; width: 1%; min-width: 42px; }
tr.del td.content { background: #3d1d1d; }
tr.ins td.content { background: #16321b; }
tr.rep td.content { background: #3a3320; }
span.del { background: #9e3a3a; border-radius: 2px; }
span.ins { background: #2d7a3f; border-radius: 2px; }
"""


def _esc(s: str) -> str:
    return _html.escape(s, quote=False)


def _char_html(ops, cls) -> str:
    """把字符级 ops 渲染为带 span 的 HTML。ops 中 tag=='=' 原样，tag 为 cls 的包裹。"""
    if not ops:
        return ""
    parts: List[str] = []
    for op in ops:
        if op.tag == "=":
            parts.append(_esc(op.text))
        else:
            parts.append(f'<span class="{cls}">{_esc(op.text)}</span>')
    return "".join(parts)


def export_html(result: DiffResult, left_title: str = "左侧", right_title: str = "右侧",
                theme: str = "light") -> str:
    css = _LIGHT_CSS if theme != "dark" else _DARK_CSS
    stats = result.stats
    rows: List[str] = []
    rows.append(f"<tr><th>行号</th><th>{_esc(left_title)}</th><th>行号</th><th>{_esc(right_title)}</th></tr>")

    lv = result.left_view
    rv = result.right_view

    for block in result.blocks:
        if block.kind == "equal":
            for off in range(block.left_end - block.left_start):
                li = block.left_start + off
                ri = block.right_start + off
                rows.append(
                    f'<tr class="eq"><td class="ln">{lv[li].number}</td>'
                    f'<td class="content">{_esc(lv[li].text)}</td>'
                    f'<td class="ln">{rv[ri].number}</td>'
                    f'<td class="content">{_esc(rv[ri].text)}</td></tr>'
                )
        elif block.kind == "replace":
            n_l = block.left_end - block.left_start
            n_r = block.right_end - block.right_start
            for off in range(max(n_l, n_r)):
                li = block.left_start + off
                ri = block.right_start + off
                if off < n_l:
                    l_line = lv[li]
                    l_html = _char_html(l_line.char_ops, "del")
                    l_num = l_line.number
                else:
                    l_html, l_num = "", ""
                if off < n_r:
                    r_line = rv[ri]
                    r_html = _char_html(r_line.char_ops, "ins")
                    r_num = r_line.number
                else:
                    r_html, r_num = "", ""
                rows.append(
                    f'<tr class="rep"><td class="ln">{l_num}</td>'
                    f'<td class="content">{l_html}</td>'
                    f'<td class="ln">{r_num}</td>'
                    f'<td class="content">{r_html}</td></tr>'
                )
        elif block.kind == "delete":
            for li in range(block.left_start, block.left_end):
                rows.append(
                    f'<tr class="del"><td class="ln">{lv[li].number}</td>'
                    f'<td class="content">{_esc(lv[li].text)}</td><td></td><td></td></tr>'
                )
        elif block.kind == "insert":
            for ri in range(block.right_start, block.right_end):
                rows.append(
                    f'<tr class="ins"><td></td><td></td>'
                    f'<td class="ln">{rv[ri].number}</td>'
                    f'<td class="content">{_esc(rv[ri].text)}</td></tr>'
                )

    summary = (
        f"{stats['changed_blocks']} 处差异 · "
        f"新增 {stats['inserted']} 行 · 删除 {stats['deleted']} 行 · 修改 {stats['changed']} 行"
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>对比报告</title>
<style>{css}</style>
</head>
<body>
<h1>文本对比报告</h1>
<p class="meta">{_esc(left_title)} ↔ {_esc(right_title)} · {_esc(summary)}</p>
<table class="diff">
{chr(10).join(rows)}
</table>
</body>
</html>
"""
