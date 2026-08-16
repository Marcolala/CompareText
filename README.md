# CompareText — 本地桌面文本对比工具

类 Beyond Compare 的本地桌面应用：双栏并排对比、字符级差异高亮、语法高亮、
差异合并编辑、HTML/Markdown 导出，以及**开发数据自动格式化**（JSON / SQL / Java 集合）。

**纯本地运行**：差异计算、格式化、导出全部在本机完成，数据不上传任何服务器。

---

## 功能总览

### 对比核心
- 双栏并排视图，行级 + **字符级差异**高亮（基于 diff-match-patch 语义清理）
- 差异统计：差异块数、新增/删除/修改行数
- 忽略规则：**忽略空格 / 忽略大小写 / 忽略空行**（仅影响匹配，不修改原文）
- 手动块级合并：光标置于差异块，一键 **复制到对侧**（← 复制到右 / → 复制到左）
- 就地编辑：任意一侧修改后自动重算差异（350ms 防抖）

### 开发数据自动格式化
| 类型 | 说明 | 示例 |
|---|---|---|
| JSON | 缩进对齐、键值/数组换行；内置 JSON5 容错解析（注释、尾逗号、单引号、无引号键） | `{"a":1,"b":[2,3]}` |
| SQL | 关键字大写、子句换行、条件对齐、括号缩进（sqlparse） | `select a,b from t where id=1` |
| Java 集合 | `Arrays.asList` / `List.of` / `Map.of` / 数组初始化 / 键值对字面量，元素换行、键值对齐 | `Arrays.asList(1,2,3)` |

- **自动识别**：按内容特征（`{`/`[` 开头可解析 → JSON；SELECT/INSERT 等关键字 → SQL；容器调用 → Java）
- 左右两侧**独立**选择格式（如左 JSON 右 SQL）
- **懒格式化**：仅当「自动格式化」开关开启时，打开/粘贴才触发排版，避免误处理纯文本
- **格式化预览**：应用前先对比「原始 vs 格式化后」，确认后可一键应用
- 格式化配置：JSON 缩进（2/4 空格/Tab）、SQL 关键字大小写、SQL 缩进风格（子句/条件对齐）、
  集合元素分隔（换行/逗号+空格）、最大嵌套层级（3/5/不限）、键值对齐

### 其他
- 语法高亮：JSON / SQL / Java（Pygments，大文件自动降级保护）
- **差异颜色语义化**：JSON 键名改动 → 橙色行背景，值改动 → 蓝色行背景
- 文件操作：菜单打开 / **拖拽打开** / 粘贴（支持 UTF-8、GB18030 等编码）
- 主题切换：浅色 / 深色（Ctrl+T）
- 导出：**HTML**（并排表格 + 字符级色块，含浅/深配色）、**Markdown**（unified diff）

---

## 快速开始

### 方式一：直接运行源码（需 Python 3.10+）

```bat
:: 1. 安装依赖（首次）
pip install --target .deps -r requirements.txt

:: 2. 启动
python run.py
```

### 方式二：构建 Windows 可执行文件

```bat
build.bat
:: 产物：dist\CompareText\CompareText.exe
```

> `.deps/` 为离线依赖目录（`pip install --target .deps`），`run.py` 会自动将其加入
> `sys.path`，因此无需激活虚拟环境。

---

## 运行测试

```bat
python -m pytest comparetext/tests -q
```

覆盖：差异引擎（含 10 万行性能冒烟）、忽略规则、字符级差异、JSON/JSON5 格式化、
SQL 格式化、Java 集合格式化（含嵌套、对齐、分隔符配置）、格式自动识别、HTML/Markdown 导出。

专项用例报告见 [`docs/format_cases.md`](docs/format_cases.md)。

---

## 项目结构

```
CompareText/
├── run.py                  # 启动入口（自动加载 .deps）
├── requirements.txt
├── build.bat               # PyInstaller 打包脚本（含应用图标）
├── assets/                 # 应用图标 icon.ico / icon.png（scripts/gen_icon.py 生成）
├── comparetext/
│   ├── app.py              # QApplication 装配（设置窗口图标）
│   ├── ui/icon.py          # 图标程序化绘制（运行时生成，不依赖资源文件）
│   ├── diff/               # 差异引擎（纯 Python，无 UI 依赖）
│   │   ├── engine.py       #   行级匹配 + 字符级细化 + 忽略规则
│   │   └── model.py        #   DiffResult / DiffBlock / Line / CharOp
│   ├── format/             # 格式化引擎（纯 Python）
│   │   ├── jsonfmt.py      #   JSON/JSON5（容错解析 + 自定义序列化）
│   │   ├── sqlfmt.py       #   SQL（sqlparse）
│   │   ├── javafmt.py      #   Java 集合自定义规则引擎
│   │   ├── detector.py     #   自动识别
│   │   └── registry.py     #   配置与统一入口
│   ├── ui/                 # PySide6 界面
│   │   ├── mainwindow.py   #   主窗口
│   │   ├── diffpane.py     #   对比面板（行号栏/拖拽/粘贴）
│   │   ├── syntax.py       #   差异 + Pygments 语法高亮器
│   │   ├── themes.py       #   浅色/深色主题
│   │   ├── settings_dialog.py
│   │   └── preview_dialog.py
│   ├── export/             # HTML / Markdown 导出（纯 Python）
│   └── tests/              # 单元测试
├── scripts/                # 冒烟/截图/像素验证/图标生成脚本
├── docs/                   # 文档与测试报告
└── screenshots/            # 运行截图
```

---

## 性能说明

- 行级差异使用 `difflib.SequenceMatcher(autojunk=False)`，10 万行对比冒烟测试通过
  （测试用例 `test_large_diff_smoke`，限定 15s 内完成，实际远快于此）。
- 字符级差异仅对"被修改的行对"运行 diff-match-patch（`Diff_Timeout=0.5s`），
  不会对全文做字符级比对。
- 大文件（> 2MB）自动关闭语法高亮，保证编辑流畅；差异高亮不受影响。

---

## 已知限制（后续增强方向）

- 手动对齐（拖线对齐差异行）未实现，可用"块级复制"完成合并。
- 结构化差异折叠（按 JSON 节点折叠）未实现。
- 三向合并未实现。

## 许可证

MIT（见 [LICENSE](LICENSE)）。依赖组件：PySide6 (LGPL)、Pygments、sqlparse、
diff-match-patch（Apache 2.0）。
