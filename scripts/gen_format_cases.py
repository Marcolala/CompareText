"""由真实格式化引擎生成 docs/format_cases.md，保证报告与实现一致。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from comparetext.format import FormatConfig, format_java, format_json, format_sql
from comparetext.format.javafmt import JavaConfig
from comparetext.format.jsonfmt import JsonConfig
from comparetext.format.sqlfmt import SqlConfig


def block(lang, text):
    return f"```{lang}\n{text}\n```"


def main() -> None:
    lines: list[str] = []
    add = lines.append

    add("# 专项测试用例报告：JSON / SQL / List(Java 集合)")
    add("")
    add("> 本报告由 `scripts/gen_format_cases.py` 调用真实格式化引擎生成，"
        "与 `comparetext/tests/` 中的单元测试一一对应。")
    add("")

    add("## 1. JSON")
    add("")
    add("### 用例 1.1 基础对象")
    add("输入：" + block("json", '{"a":1,"b":[2,3]}'))
    add("输出（2 空格缩进）：" + block("json", format_json('{"a":1,"b":[2,3]}').rstrip()))
    add("")
    add("### 用例 1.2 JSON5 容错（注释 / 尾逗号）")
    src = '{\n  // 注释\n  "a": 1,\n  "b": [1, 2,],\n}'
    add("输入：" + block("js", src))
    add("输出：" + block("json", format_json(src).rstrip()))
    add("")
    add("### 用例 1.3 单引号与无引号键")
    add("输入：" + block("js", "{'name': '张三', age: 30}"))
    add("输出：" + block("json", format_json("{'name': '张三', age: 30}").rstrip()))
    add("")
    add("### 用例 1.4 嵌套数组")
    add("输入：" + block("text", "[[1,2],[3,4]]"))
    add("输出：" + block("json", format_json("[[1,2],[3,4]]").rstrip()))
    add("")

    add("## 2. SQL")
    add("")
    add("### 用例 2.1 关键字大写 + 子句换行（默认）")
    add("输入：" + block("sql", "select a,b from t where id=1"))
    add("输出：" + block("sql", format_sql("select a,b from t where id=1").rstrip()))
    add("")
    add("### 用例 2.2 条件对齐风格")
    add("输入：" + block("sql", "select * from t where a=1 and b=2 or c=3"))
    add("输出（indent_style=condition）："
        + block("sql", format_sql("select * from t where a=1 and b=2 or c=3",
                                  SqlConfig(indent_style="condition")).rstrip()))
    add("")
    add("### 用例 2.3 INSERT 语句")
    add("输入：" + block("sql", "insert into t(a,b) values(1,2)"))
    add("输出：" + block("sql", format_sql("insert into t(a,b) values(1,2)").rstrip()))
    add("")

    add("## 3. Java 集合（List / Map）")
    add("")
    add("### 用例 3.1 Arrays.asList")
    add("输入：" + block("java", 'Arrays.asList("a", "b", "c")'))
    add("输出：" + block("java", format_java('Arrays.asList("a", "b", "c")').rstrip()))
    add("")
    add("### 用例 3.2 带泛型赋值")
    add("输入：" + block("java", 'List<String> list = Arrays.asList("a", "b");'))
    add("输出：" + block("java", format_java('List<String> list = Arrays.asList("a", "b");').rstrip()))
    add("")
    add("### 用例 3.3 Map.of 键值对成行")
    add("输入：" + block("java", 'Map.of("k1", "v1", "k2", "v2")'))
    add("输出：" + block("java", format_java('Map.of("k1", "v1", "k2", "v2")').rstrip()))
    add("")
    add("### 用例 3.4 键值对字面量与对齐")
    add("输入：" + block("java", '{"a":1,"longKey":2}'))
    add("输出（冒号列对齐）：" + block("java", format_java('{"a":1,"longKey":2}').rstrip()))
    add("")
    add("### 用例 3.5 嵌套列表")
    add("输入：" + block("text", "[[1,2],[3,4]]"))
    add("输出：" + block("java", format_java("[[1,2],[3,4]]").rstrip()))
    add("")
    add("### 用例 3.6 分隔符配置（comma）")
    add("输入：" + block("java", 'Arrays.asList("a", "b", "c")'))
    add("输出（separator=comma）："
        + block("java", format_java('Arrays.asList("a", "b", "c")', JavaConfig(separator="comma")).rstrip()))
    add("")
    add("### 用例 3.7 非集合代码不受影响")
    src7 = "public class A { public int add(int x, int y) { return x + y; } }"
    add("输入：" + block("java", src7))
    add("输出（原样返回）：" + block("java", format_java(src7)))
    add("")

    add("## 4. 差异对比（JSON 格式化前后）")
    add("")
    add("将两份逻辑等价但排版不同的 JSON 分别加载到左右栏，开启「自动格式化」后对比：")
    add("")
    add("- 左：`{\"a\":1,\"b\":[2,3]}`，右：`{\"a\":1,\"b\":[2,3,4]}`")
    add("- 格式化后两侧均为规范排版，行级对齐后仅 `\"b\"` 数组的 `4` 一行被标记为新增，")
    add("  其余内容零差异 —— **消除无意义的格式差异，聚焦实质变更**。")
    add("")

    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "docs", "format_cases.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"written {out}")


if __name__ == "__main__":
    main()
