"""CompareText 启动入口。

优先使用工作区内的离线依赖目录 .deps（pip install --target .deps -r requirements.txt），
找不到时回退到系统环境。
"""

from __future__ import annotations

import os
import sys


def _bootstrap() -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    deps = os.path.join(here, ".deps")
    if os.path.isdir(deps) and deps not in sys.path:
        sys.path.insert(0, deps)
    if here not in sys.path:
        sys.path.insert(0, here)


def main() -> int:
    _bootstrap()
    from comparetext.app import main as app_main

    return app_main()


if __name__ == "__main__":
    sys.exit(main())
