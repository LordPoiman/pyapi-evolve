# 规则说明（R01–R15）

本文档描述 PyApiEvolve 的变更分类口径、严重级别与实现约定。规则由 `src/pyapi_evolve/diff/`
实现，每条规则在 `tests/test_rules.py` 中都有正反例。

## 1. 严重级别

| 级别 | 含义 | 对 SemVer 的影响 |
| --- | --- | --- |
| `BREAKING` | 破坏源码级兼容（调用方需要改代码或行为预期变化） | 期望 MAJOR |
| `DEPRECATION` | 符号被标记为弃用，但当前仍可用 | 期望 MINOR |
| `COMPATIBLE` | 向后兼容的新增或放宽 | 期望 MINOR |
| `INFO` | 注解变化、调用方不可见的改名等提示信息 | 不提高期望级别 |
| `INTERNAL` | 私有符号增减，仅统计数量，不逐条列入 `changes` | 不提高期望级别 |

## 2. 公共 API 判定

1. 模块路径包含下划线开头的段（如 `pkg._internal`）视为私有模块，其符号 `is_public = False`。
2. 若模块定义了 `__all__`：`__all__` 中的名字为公开 API；不在列表中的顶层定义为私有。
   `__all__` 中列出但未在当前模块显式定义的名字（`if TYPE_CHECKING:` 导入、通过模块
   `__getattr__` 懒加载等）会生成 kind 为 `reexport` 的存在性符号。
3. 若模块没有 `__all__` 且是包 `__init__.py`：相对导入（`from .x import y`）的非下划线名字
   视为公开再导出（覆盖 click 7.1 这类移除 `__all__` 的写法）；普通模块中的裸导入不计入 API。
4. 类成员：仅当类本身公开时进入 API；方法名不以 `_` 开头，或命中 `public_dunders` 白名单
   （`__call__`、`__enter__`、`__exit__`、`__iter__`、`__len__` 等）。`__init__` 不作为方法符号，
   其参数折叠到所属类（`class C:` 的 `params` 即构造参数）。
5. 以下内容被忽略：`object` 基类、私有基类在快照中的 `bases` 展示、`if`/`try` 等复合语句内的定义。

### 继承解析

后端只记录"文本上定义"的成员；提取器随后解析继承关系并把继承成员物化到子类：

- 解析范围：同一模块内的类，以及同一顶层包内**唯一同名**的类（例如 `flask.App(Scaffold)`
  跨 `flask.app` / `flask.scaffold`）；有多个同名候选时不做猜测。
- 复制内容：继承的 `__init__` 参数（仅当子类没有自己的 `__init__`）与公共/私有成员
  （`inherited = True`）。
- 去重约定：继承成员只在**定义它的类**上报告变更；`diff` 引擎不单独为继承成员产生 R02 / R12，
  两边都仅继承的成员不重复比较签名。

## 3. 规则表

| 规则 | 类别 | 触发条件 | 级别 | 置信度 | 对应测试（tests/test_rules.py） |
| --- | --- | --- | --- | --- | --- |
| R01 | 模块 | 公共模块从新版本中消失 | BREAKING | high | `test_module_removed_and_added` |
| R02 | 符号 | 公共函数 / 类 / 方法 / 属性 / 再导出被删除，或移出 `__all__` 变为私有 | BREAKING | high | `test_removed_public_function_and_new_public_symbol`、`test_removed_from_all_is_breaking_removal`、`test_deprecated_symbol_removal_sets_flag` |
| R03 | 重命名 | 删除与新增符号同作用域、同 kind，相似度 ≥ 阈值 | BREAKING | high/medium | `test_rename_detected_with_similarity`、`test_rename_not_detected_when_dissimilar`、`test_rename_not_detected_across_modules` |
| R04 | 参数 | 删除参数，或 `pos_or_kw` / `kwonly` 参数被改名 | BREAKING | high | `test_r04_param_removed`、`test_r04_kwonly_param_removed`、`test_r04_param_renamed_positional_or_keyword`、`test_r04_kwonly_param_renamed` |
| R05 | 参数 | 新增无默认值的必选参数（位置或仅关键字） | BREAKING | high | `test_r05_required_parameter_added`、`test_r05_required_kwonly_parameter_added` |
| R06 | 参数 | 原带默认值的参数变为必选（默认值被移除） | BREAKING | high | `test_r06_default_removed`、`test_r06_kwonly_default_removed` |
| R07 | 参数 | 参数传递方式收窄：`pos_or_kw→posonly/kwonly`、`posonly→kwonly`、`kwonly→posonly` | BREAKING | high | `test_r07_narrowing_pos_or_kw_to_posonly`、`test_r07_narrowing_pos_or_kw_to_kwonly`、`test_r07_posonly_to_kwonly_is_breaking` |
| R08 | 调用约定 | `async` ↔ 同步；`property` ↔ 方法；`staticmethod` / `classmethod` 切换；符号 kind 改变 | BREAKING | high | `test_r08_async_flip`、`test_r08_property_to_method`、`test_r08_method_to_property`、`test_r08_staticmethod_to_classmethod_no_param_noise` |
| R09 | 类 | 公开基类被移除（同模块基类链已展开；私有基类与 `object` 不计） | BREAKING | medium | `test_r09_base_removed`、`test_r09_base_added_is_not_breaking`、`test_removing_private_base_class_is_not_r09` |
| R10 | 行为 | 参数默认值取值变化（规范化后的表达式不同） | BREAKING | medium | `test_r10_default_value_changed`、`test_r10_equivalent_default_literal_is_not_reported` |
| R11 | 弃用 | 旧版未弃用、新版出现 `DeprecationWarning` / `PendingDeprecationWarning` 警告、`@deprecated` 类装饰器或 docstring `deprecated` 标注 | DEPRECATION | high | `test_r11_new_deprecation_warning`、`test_r11_docstring_and_decorator_deprecation`、`test_r11_not_emitted_when_already_deprecated` |
| R12 | 兼容 | 新增公共模块 / 类 / 函数 / 方法 / 属性 / 再导出符号 | COMPATIBLE | high | `test_removed_public_function_and_new_public_symbol`、`test_module_removed_and_added` |
| R13 | 兼容 | 新增可选参数、`*args` / `**kwargs`；必选参数变为可选；参数传递方式放宽（`posonly`/`kwonly` → `pos_or_kw`） | COMPATIBLE | high | `test_r13_optional_parameter_added`、`test_r13_various_compatible_signature_changes`、`test_r13_widening_kinds_is_compatible` |
| R14 | 类型 | 参数或返回值注解变化；`posonly` / `*args` / `**kwargs` 改名（调用方不可见） | INFO | medium | `test_r14_annotation_changes`、`test_r14_equivalent_annotation_formatting_ignored`、`test_posonly_and_vararg_renames_are_info_only` |
| R15 | 内部 | 私有符号增删（只记入 `ChangeSet.internal` 与 `summary["INTERNAL"]`） | INTERNAL | — | `test_internal_private_churn_counted_not_listed`、`test_unchanged_sources_produce_no_changes` |

补充约定：

- **参数对齐**：先按"去掉 `*` 前缀后的参数名"匹配；同名参数比较 kind、默认值与注解。
  未能匹配的旧参数与新参数按 kind 分组、按声明顺序配对：`pos_or_kw` / `kwonly` 配对记为 R04 改名，
  `posonly` / `vararg` / `kwarg` 配对记为 R14。剩余旧参数为 R04 删除，剩余新参数按是否有默认值
  记为 R05 或 R13。
- **默认值比较**：`ast.literal_eval` 成功时用 `repr` 规范化（`"a"` 与 `'a'` 等价），
  否则折叠空白后按文本比较。
- **注解比较**：解析为表达式后由 `ast.unparse` 规范化（`List[ int ]` 与 `List[int]` 等价）。
- **R08 描述符切换提前返回**：`staticmethod`/`classmethod`/`property` 切换会导致 `self`/`cls`
  位置变化，因此只报 R08，不再衍生参数增删噪音。
- **R09**：旧基类若被新版本的子类链传递继承（如 `ParamType` → `_NumberParamTypeBase(ParamType)`），
  不算移除；名称以 `_` 开头的私有基类不参与比较。

## 4. 重命名启发式

仅对同作用域（顶层按模块、方法按所属类）、同 kind（`function` / `class` / `method` / `property`）
的"删除符号 ↔ 新增符号"候选计算：

```
score = 0.4 · 参数名 Jaccard 系数
      + 0.3 · 参数签名文本相似度 (difflib.SequenceMatcher)
      + 0.3 · docstring 首行相似度
```

- 双方都无参数时 Jaccard 取中性值 0.5；任一方无 docstring 时文档相似度取 0。
- 守卫：若双方都有 docstring 且文档相似度 < 0.5，直接拒绝配对（避免仅凭签名形状误配）。
- 按分数降序贪心配对，每个符号最多使用一次；`score ≥ rename_threshold`（默认 0.7）时输出 R03，
  `score ≥ 0.9` 时置信度为 high，否则 medium，并附带三项子分数作为证据。
- 属性 / 再导出不参与重命名检测；重命名可通配置 `rename_detection = false` 关闭。

## 5. 弃用识别

满足任一条件即标记 `deprecated = true`：

1. 函数体（含嵌套调用）出现 `warnings.warn(..., DeprecationWarning)` 或
   `PendingDeprecationWarning`（位置参数或 `category=` 关键字均可），消息中的字符串字面量
   记录为 `deprecation_message`；
2. 装饰器名称末段包含 `deprecated`（如 `@deprecated("...")`、`typing_extensions.deprecated`）；
3. 模块 / 函数 / 类的 docstring 包含 `deprecated`（大小写不敏感，如 Sphinx 的 `.. deprecated::`）。

类的弃用只扫描类体顶层语句与 `__init__`，避免把某个方法内部的警告误归到整个类。
`R11` 仅在"旧版未弃用 → 新版弃用"时触发；一直弃用的符号不重复报告。

## 6. SemVer 对账

实现见 `src/pyapi_evolve/model.py` 与 `diff/semver.py`：

| 条件 | 期望级别（`zero_major_as_minor = true`，默认） | 期望级别（`false`，严格模式） |
| --- | --- | --- |
| 存在 `BREAKING` 且主版本 > 0 | `major` | `major` |
| 存在 `BREAKING` 且主版本 = 0 | `minor` | `major` |
| 否则存在 `DEPRECATION` / `COMPATIBLE` 且主版本 > 0 | `minor` | `minor` |
| 否则存在 `DEPRECATION` / `COMPATIBLE` 且主版本 = 0 | `none`（不强制） | `minor` |
| 只有 `INFO` / `INTERNAL` 或无变化 | `patch` | `patch` |

- 实际级别由版本号按 MAJOR / MINOR / PATCH 字段变化判定（PEP 440 解析，允许 `v` 前缀）。
- 当 `rank(实际级别) < rank(期望级别)` 时 `is_violation = true`；等级序：
  `none(0) < patch(1) < minor(2) < major(3)`。
- 违规不等同于"行为错误"：例如仅在 PATCH 版本中新增一个可选参数也会按严格 SemVer 判为违规，
  报告中同时给出实际 / 期望级别与各严重级别计数，便于读者区分"破坏型违规"和"新增型违规"。
- **弃用滞后**：在相邻版本序列中，记录符号首次带 `deprecated = true` 的版本下标 `i` 与之后首次
  不再出现在公共 API 中的下标 `j`，`lag = j - i`；直到最后一个版本仍未移除的计入 `pending`。
