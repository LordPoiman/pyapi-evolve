# 设计说明

## 1. 数据流

```
sdist / 源码目录
      │  extract_snapshot（libcst 为主，ast 回退；跨模块继承解析）
      ▼
Snapshot JSON（每版本一份：modules + symbols + parse_errors）
      │  diff_snapshots（R01–R15 规则 + 重命名启发式 + SemVer 对账）
      ▼
ChangeSet JSON（changes + summary + internal + actual/expected bump + is_violation）
      │  build_report（聚合 + 弃用滞后 + 热点）
      ▼
Markdown / 自包含 HTML / CSV / charts PNG
```

## 2. 模块职责

| 模块 | 职责 |
| --- | --- |
| `extract/loader.py` | 源码根定位（`src/` 布局、sdist 外层目录、单文件模块）、包/模块发现、忽略规则 |
| `extract/libcst_backend.py` | libcst 递归提取：函数、类、参数、装饰器、弃用警告、`__all__`、导入与再导出 |
| `extract/ast_backend.py` | 标准库 `ast` 同构实现，作为解析失败回退与一致性对照 |
| `extract/common.py` | 规范化（注解 / 默认值 / docstring / 装饰器）、overload 与 property 合并、公共性判定、继承物化 |
| `extract/extractor.py` | 遍历模块、选择后端、收集解析错误、先统一继承解析再生成符号 |
| `diff/rules.py` | 单个公共符号的 R04–R14 判定 |
| `diff/matcher.py` | R03 重命名相似度评分与贪心配对 |
| `diff/deprecation.py`、`diff/semver.py` | 弃用转换与 SemVer 对账辅助函数 |
| `diff/__init__.py` | 快照级 diff：模块增删、符号增删、重命名、公共符号比较、继承成员去重、排序 |
| `history/sdist_source.py` | 语料清单解析、PyPI JSON 查询、sdist 下载 / 缓存 / 安全解压、镜像 URL 重写 |
| `history/git_source.py` | 本地 Git 仓库 tag 列举与 `git archive` 导出（P1 辅助） |
| `report/aggregator.py` | 快照加载、逐项目排序、相邻差分、弃用滞后、热点模块统计 |
| `report/charts.py` | matplotlib 图表（API 增长、逐版本破坏性变更、语料总览），图内文字用英文避免字体缺失 |
| `report/render_md.py`、`render_html.py` | Markdown 报告与单文件自包含 HTML 报告（内联 CSS、base64 图片、无外链） |
| `report/__init__.py` | 报告编排：写 `report.md`、`index.html`、`metrics.csv`、`changes.json` |
| `cli.py` | `collect` / `diff` / `report` / `corpus fetch` 子命令 |

## 3. 关键设计决策

### 3.1 Snapshot 为中间层，diff 无状态

提取（collect）与比较（diff）/ 聚合（report）解耦：快照是纯 JSON，可缓存、可手工构造、可单独归档；
`diff` 只依赖两份快照，便于单测与复现。`report` 自动扫描目录内快照并按语义版本排序后重算相邻差分，
不需要额外维护 changes 目录。

### 3.2 libcst 主后端 + ast 回退

- libcst 的 CST 保留源码位置与原始表达式文本，能够稳定处理装饰器、注释、复杂默认值；
  通过 `MetadataWrapper` + `PositionProvider` 记录行号用于报告定位。
- `ast` 后端独立实现同一套 `RawDef` 提取逻辑，两个后端在测试中逐字段比对（除行号归一化）。
- `backend = "auto"` 时若 libcst 抛出任何解析异常则自动改用 ast，并在 `Snapshot` 中记录失败信息；
  `backend = "libcst"` / `"ast"` 则只使用指定后端用于对比实验。

### 3.3 RawDef → 继承物化 → Symbol

- 解析层先输出与后端无关的 `RawDef`（含私有类成员），再经 `apply_inheritance` 做跨模块继承物化，
  最后 `finalize_symbols` 应用公共性规则并生成带稳定 key（`module.qualname`）的 `Symbol`。
- 继承物化的目的：避免"构造函数/方法上移到基类"被误判为删除；私有基类（如 click 的
  `_NumberRangeBase`）的成员被复制到公开子类后成为公开 API 的一部分。
- 为避免重复计数：继承成员带 `inherited=True`；diff 引擎对继承成员不产生独立的 R02 / R12，
  且双方均继承的成员不重复比较签名（变更在定义类上报告一次）。

### 3.4 稳定输出与可测试性

- 符号列表、变更列表、快照 JSON 均按确定顺序输出（模块名 / 规则 + 符号排序）。
- 所有网络访问集中在 `history/sdist_source.py`，测试通过本地 HTTP 服务器验证下载、缓存、镜像重写。
- 图表不依赖网络；HTML 报告不引用任何外部 URL，适合离线提交与归档。

## 4. 已知取舍

- 静态分析只覆盖语法可见的 API，不执行代码、不解析类型检查器的推导结果。
- 继承只解析同模块与同顶层包内唯一同名基类；第三方基类（如 `dict`、`Generic[T]` 展开）保留文本不解析。
- 顶层控制流（`if` / `try`）中的定义被跳过；对动态生成 API（`__getattr__` 导出但未列入 `__all__`）
  只能看到模块自身的公共定义。
- SemVer 违规率对"新增型违规"较敏感；报告通过实际/期望级别列让读者自行区分。
