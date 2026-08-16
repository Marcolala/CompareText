# 专项测试用例报告：JSON / SQL / List(Java 集合)

> 本报告由 `scripts/gen_format_cases.py` 调用真实格式化引擎生成，与 `comparetext/tests/` 中的单元测试一一对应。

## 1. JSON

### 用例 1.1 基础对象
输入：```json
{"a":1,"b":[2,3]}
```
输出（2 空格缩进）：```json
{
  "a": 1,
  "b": [
    2,
    3
  ]
}
```

### 用例 1.2 JSON5 容错（注释 / 尾逗号）
输入：```js
{
  // 注释
  "a": 1,
  "b": [1, 2,],
}
```
输出：```json
{
  "a": 1,
  "b": [
    1,
    2
  ]
}
```

### 用例 1.3 单引号与无引号键
输入：```js
{'name': '张三', age: 30}
```
输出：```json
{
  "name": "张三",
  "age": 30
}
```

### 用例 1.4 嵌套数组
输入：```text
[[1,2],[3,4]]
```
输出：```json
[
  [
    1,
    2
  ],
  [
    3,
    4
  ]
]
```

## 2. SQL

### 用例 2.1 关键字大写 + 子句换行（默认）
输入：```sql
select a,b from t where id=1
```
输出：```sql
SELECT a,
       b
FROM t
WHERE id = 1
```

### 用例 2.2 条件对齐风格
输入：```sql
select * from t where a=1 and b=2 or c=3
```
输出（indent_style=condition）：```sql
SELECT *
  FROM t
 WHERE a = 1
   AND b = 2
    OR c = 3
```

### 用例 2.3 INSERT 语句
输入：```sql
insert into t(a,b) values(1,2)
```
输出：```sql
INSERT INTO t(a, b)
VALUES(1,2)
```

## 3. Java 集合（List / Map）

### 用例 3.1 Arrays.asList
输入：```java
Arrays.asList("a", "b", "c")
```
输出：```java
Arrays.asList(
    "a",
    "b",
    "c"
)
```

### 用例 3.2 带泛型赋值
输入：```java
List<String> list = Arrays.asList("a", "b");
```
输出：```java
List<String> list = Arrays.asList(
    "a",
    "b"
);
```

### 用例 3.3 Map.of 键值对成行
输入：```java
Map.of("k1", "v1", "k2", "v2")
```
输出：```java
Map.of(
    "k1", "v1",
    "k2", "v2"
)
```

### 用例 3.4 键值对字面量与对齐
输入：```java
{"a":1,"longKey":2}
```
输出（冒号列对齐）：```java
{
    "a"       : 1,
    "longKey" : 2
}
```

### 用例 3.5 嵌套列表
输入：```text
[[1,2],[3,4]]
```
输出：```java
[
    [
        1,
        2
    ],
    [
        3,
        4
    ]
]
```

### 用例 3.6 分隔符配置（comma）
输入：```java
Arrays.asList("a", "b", "c")
```
输出（separator=comma）：```java
Arrays.asList("a", "b", "c")
```

### 用例 3.7 非集合代码不受影响
输入：```java
public class A { public int add(int x, int y) { return x + y; } }
```
输出（原样返回）：```java
public class A { public int add(int x, int y) { return x + y; } }
```

## 4. 差异对比（JSON 格式化前后）

将两份逻辑等价但排版不同的 JSON 分别加载到左右栏，开启「自动格式化」后对比：

- 左：`{"a":1,"b":[2,3]}`，右：`{"a":1,"b":[2,3,4]}`
- 格式化后两侧均为规范排版，行级对齐后仅 `"b"` 数组的 `4` 一行被标记为新增，
  其余内容零差异 —— **消除无意义的格式差异，聚焦实质变更**。
