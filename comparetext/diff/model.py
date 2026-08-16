"""差异模型：DiffResult / DiffBlock / Line / CharOp。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class CharOp:
    """字符级差异片段。

    tag:
        '='  两侧相同
        '-'  仅左侧存在（删除）
        '+'  仅右侧存在（插入）
    """

    tag: str
    text: str


@dataclass
class Line:
    """单个显示行及其差异状态。

    status:
        'equal'   相同
        'replace' 被修改（左右成对，char_ops 给出字符级差异）
        'delete'  仅左侧存在
        'insert'  仅右侧存在
    """

    text: str
    status: str = "equal"
    number: int = 0  # 1-based 原始行号
    char_ops: Optional[List[CharOp]] = None


@dataclass
class DiffBlock:
    """一个连续的差异块，左右各覆盖 [start, end) 行区间（半开）。"""

    kind: str  # 'equal' | 'replace' | 'delete' | 'insert'
    left_start: int
    left_end: int
    right_start: int
    right_end: int

    @property
    def is_change(self) -> bool:
        return self.kind != "equal"


@dataclass
class DiffResult:
    """一次对比的完整结果。

    left_view / right_view: 与各自文本行一一对应的显示行数组。
    blocks: 细粒度差异块（含 equal），供 UI 做块级操作。
    stats: 统计信息。
    """

    left_text: str
    right_text: str
    left_view: List[Line] = field(default_factory=list)
    right_view: List[Line] = field(default_factory=list)
    blocks: List[DiffBlock] = field(default_factory=list)
    stats: dict = field(default_factory=dict)
