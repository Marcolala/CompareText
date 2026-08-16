"""差异引擎子包。"""

from .engine import IgnoreOptions, compute_diff, find_block, split_lines
from .model import CharOp, DiffBlock, DiffResult, Line

__all__ = [
    "IgnoreOptions",
    "compute_diff",
    "find_block",
    "split_lines",
    "CharOp",
    "DiffBlock",
    "DiffResult",
    "Line",
]
