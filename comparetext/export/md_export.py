"""Markdown 差异报告导出（unified diff 风格，纯 Python）。"""

from __future__ import annotations

from typing import List

from comparetext.diff import DiffResult


def export_markdown(result: DiffResult, left_title: str = "左侧", right_title: str = "右侧") -> str:
    stats = result.stats
    lines: List[str] = []
    lines.append(f"# 对比报告：{left_title} ↔ {right_title}")
    lines.append("")
    lines.append(
        f"- 差异块：{stats['changed_blocks']} · 新增 {stats['inserted']} 行 · "
        f"删除 {stats['deleted']} 行 · 修改 {stats['changed']} 行"
    )
    lines.append("")

    lv = result.left_view
    rv = result.right_view
    body: List[str] = []
    context = 0  # 连续等值行计数
    last_was_change = False

    for block in result.blocks:
        if block.kind == "equal":
            for off in range(block.left_end - block.left_start):
                li = block.left_start + off
                body.append(" " + lv[li].text)
            last_was_change = False
        elif block.kind == "replace":
            n_l = block.left_end - block.left_start
            n_r = block.right_end - block.right_start
            for off in range(max(n_l, n_r)):
                li = block.left_start + off
                ri = block.right_start + off
                if off < n_l:
                    body.append("- " + lv[li].text)
                if off < n_r:
                    body.append("+ " + rv[ri].text)
            last_was_change = True
        elif block.kind == "delete":
            for li in range(block.left_start, block.left_end):
                body.append("- " + lv[li].text)
            last_was_change = True
        elif block.kind == "insert":
            for ri in range(block.right_start, block.right_end):
                body.append("+ " + rv[ri].text)
            last_was_change = True

    # 清理空行前缀（避免全空行文件输出一堆空行）
    body = [ln if ln.strip() else (" " if ln.startswith(" ") else ln) for ln in body]
    lines.append("```diff")
    lines.extend(body)
    lines.append("```")
    lines.append("")
    return "\n".join(lines)
