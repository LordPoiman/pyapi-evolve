# 评估与实验

本文件记录 PyApiEvolve 在合成用例与真实开源库语料上的实验结果。所有数据可由
`pyapievolve corpus fetch corpus.toml` + `python scripts/run_benchmark.py` 复现。

## 1. 实验环境

| 项目 | 配置 |
| --- | --- |
| 操作系统 | Windows 11（笔记本，单进程运行） |
| Python | 3.13.14 |
| 关键依赖 | libcst 1.10.0、matplotlib 3.11.2、packaging 26.4、pytest 9.2.0 |
| 语料来源 | PyPI 镜像（清华 `pypi.tuna.tsinghua.edu.cn`）的 sdist |
| 语料规模 | 5 个项目、93 个稳定版本、88 个相邻版本对 |

## 2. E1 规则与单元测试

`pytest` 共 119 项测试用例（116 个测试函数，含参数化）全部通过。测试全部基于临时生成的合成包，
不访问网络与真实语料，覆盖：

- 双后端（libcst / ast）在丰富语法上的逐字段一致性；自动回退与显式后端的错误行为；
- 公共性判定：`__all__`、下划线规则、私有模块、魔术方法白名单、包 `__init__` 相对导入再导出、
  `TYPE_CHECKING` / 懒加载导出、私有类成员不进入公共 API；
- 继承解析：同模块、同包跨模块、私有基类、`__init__` 继承与显式覆盖、同名歧义不猜测、
  继承成员变更只在定义类报告一次；
- R01–R15 每条规则的正反例（含默认值 / 注解的等价写法不误报）、重命名阈值与文档相似度守卫；
- SemVer 各分支（`0.y.z` 策略开关、破坏型 / 新增型违规、仅有 INFO 变化）；
- 报告渲染（Markdown / 自包含 HTML / CSV / JSON）、CLI 子命令、本地 HTTP 模拟的 sdist 下载、
  缓存命中、镜像 URL 重写与 tar 路径穿越防护。

## 3. E2 真实开源库实证

### 3.1 总览

| 项目 | 版本数 | 版本对 | API 符号（首→末，含继承成员） | BREAKING | DEPRECATION | COMPATIBLE | 违规数 | 违规率 | 弃用滞后（均值 / 样本 / 仍弃用） |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| click | 17 | 16 | 522 → 617 | 32 | 5 | 94 | 4 | 25.0% | 4.67 / 6 / 2 |
| flask | 21 | 20 | 391 → 527 | 189 | 22 | 272 | 12 | 60.0% | 3.11 / 27 / 11 |
| pydantic | 20 | 19 | 930 → 1541 | 713 | 23 | 1201 | 14 | 73.7% | 10.00 / 9 / 49 |
| requests | 20 | 19 | 284 → 301 | 3 | 1 | 18 | 5 | 26.3% | — / 0 / 4 |
| rich | 15 | 14 | 585 → 840 | 109 | 1 | 384 | 7 | 50.0% | 3.00 / 1 / 1 |
| **合计** | **93** | **88** | — | **1046** | **52** | **1969** | **42** | **47.7%** | — |

> API 符号数包含物化到子类的继承成员，仅用于观察量级，不宜与外部工具直接对比。

规则级分布（全部项目累计）：R01 4、R02 675、R03 7、R04 123、R05 53、R06 4、R07 46、R08 46、
R09 18、R10 70、R11 52、R12 1732、R13 237、R14 1133、INTERNAL 计入 `summary["INTERNAL"]` 不逐条列出。

### 3.2 违规结构：破坏型 vs 新增型

42 个违规版本对可拆为：

| 项目 | 违规数 | 含 BREAKING 的违规（破坏型） | 仅新增 / 弃用的违规（新增型） |
| --- | --- | --- | --- |
| click | 4 | 3 | 1 |
| flask | 12 | 7 | 5 |
| pydantic | 14 | 12 | 2 |
| requests | 5 | 3 | 2 |
| rich | 7 | 7 | 0 |
| **合计** | **42** | **32** | **10** |

- **破坏型违规**指在 MINOR / PATCH 版本中合入了破坏性变更（0.x 项目已按策略处理），例如
  rich 13.0.0→13.1.0 将 `Traceback.__init__` 的多数参数改为仅关键字（23 条 R07）、
  click 8.1.3→8.1.4 的补丁版本中移除 2 个公共符号；
- **新增型违规**指 PATCH 版本中出现 COMPATIBLE 新增或 DEPRECATION（如 click 8.0.0→8.0.1
  为 `BaseCommand.main` 增加可选参数、flask 1.0→1.0.2 新增公共函数 `get_load_dotenv`）。
  按严格 SemVer 这类发布也应升 MINOR，但其风险远低于破坏型违规，报告中通过"实际 / 期望级别"列区分。

### 3.3 主要观察

1. **大版本重写是破坏性变更的主要来源**：pydantic 1.10.13→2.0.2 单次迁移贡献 597 条 BREAKING；
   flask 2.2.5→3.0.0、click 7.1.2→8.0.0（20 条）等也集中在 MAJOR 发布，且这些 MAJOR 发布本身
   均未被判为违规。
2. **稳定库的演化更克制**：requests 20 个版本之间仅 3 条 BREAKING，违规主要来自默认值变化
   （`default of ... changed`）和 PATCH 中新增可选参数；rich 虽 API 规模大、迭代快，但 109 条
   BREAKING 中有 23 条来自 R07（参数收窄）与 23 条 R10（默认值变化）。
3. **弃用到移除的周期差异明显**：pydantic 平均滞后 10 个版本间隔（v1 系列大量弃用跨入 v2 才移除，
   且截至 2.8.2 仍有 49 个已弃用符号未移除）；click 4.67、flask 3.11、rich 3.00。
   这说明"标记弃用"与实际删除之间通常间隔多个 minor 版本。
4. **热点模块**：click 集中在 `click.core`（46 次公共变更）、`click.shell_completion`（24）；
   flask 为 `flask.sansio`（101）、`flask.blueprints`（77）、`flask.scaffold`（74）；
   pydantic 为 `pydantic.v1`（749，v2 中内嵌的兼容层）、`pydantic.types`（125）、`pydantic.fields`（123）；
   rich 为 `rich.console`（78）、`rich.traceback`（51）；requests 为 `requests.compat`（8）。

## 4. E3 准确率核对（案例级）

选取 3 个跨大版本迁移，对照 sdist 自带的 `CHANGES.rst` / `HISTORY.md` 与源码进行人工抽查。

| 迁移 | 实际 / 期望 | 检测结果 | 人工确认的真阳性示例 | 观察到的误报 / 噪音 | 已知漏报或弱项 |
| --- | --- | --- | --- | --- | --- |
| click 7.1.2 → 8.0.0 | major / major | B 20、D 4、C 78 | `MultiCommand.resultcallback` 弃用（官方日志：改名 `result_callback`，旧名弃用）、`get_terminal_size` 弃用、`Result.__init__` 新增必选参数 `return_value`、`HelpFormatter.write_usage` 默认前缀变化 | `Context.invoke` / `forward` 将 `*args` 展开为 `__callback` / `__cmd` 必选参数（按位置调用仍兼容，记为 R05）；`Parameter` 类因 docstring 提到"old name is deprecated"被标为弃用（R11） | 参数级改名/弃用若保持旧关键字兼容，不会被记为 DEPRECATION |
| flask 1.1.4 → 2.0.0 | major / major | B 24、D 8、C 61 | `safe_join`、`total_seconds`、`call_factory` 等 8 处弃用；`flask.wrappers.JSONMixin`、`flask.json_available`、`make_test_environ_builder` 等移除；`send_file` 首参改名 `filename_or_fp`→`path_or_file`；`Blueprint.register(first_registration)` 参数移除 | `MethodView` 原基类 `with_metaclass(MethodViewType, View)` 文本消失被计为 R09；`SessionMixin` 的 `collections_abc.MutableMapping` 与 `collections.abc.MutableMapping` 别名差异被计为 R09；通过 `**kwargs` 兼容的旧参数名仍被 R04 判为破坏 | 运行时行为变更（如请求上下文先路由后开会话、JSON 不再用 simplejson）无法从静态语法发现；`Config.from_json` 日志写"deprecated"但源码已移除，工具按实际移除报 BREAKING |
| pydantic 1.10.13 → 2.0.2 | major / major | B 597、D 13、C 1057 | 移除 `BaseSettings`（迁至 pydantic-settings）、`GenericModel` 与 `pydantic.generics` 模块、`Constrained*` 系列、`validate_arguments`、`parse_raw_as` / `parse_file_as`、`JsonWrapper`、`Protocol`；`Field` 的 `const` / `min_items` / `max_items` / `unique_items` 参数不再支持；URL 类型由类变为 `Annotated` 别名（R08） | 多个字段参数同时增删时，R04 的按顺序配对可能给出错误改名对（如 `const` 被描述为改名为 `alias_priority`，实际是删除并新增）；部分默认值对比（R10）对内部哨兵值变化较敏感 | 动态构造的 API（`__getattr__` 未列入 `__all__` 的名字）、类型注解语义变化（仅 INFO）、运行时校验行为差异不在静态检测范围 |

**结论**：对于"符号被删 / 改名 / 参数变化 / 弃用"这类结构性变化，工具能稳定命中人工核对中
最受关注的条目；误差主要来自三类：(1) 兼容层或别名导致的文本差异（R09），
(2) docstring / 装饰器的关键词启发式（R11），(3) 同时增删多个参数时的配对归属（R04 文案）。
这些均已在 `README` 的已知限制与规则文档中说明，报告读者可结合原始 `changes.json` 复核。

## 5. E4 性能

| 项目 | 版本数 | 平均耗时 | 中位数 | 最大耗时 | 合计 | 解析错误 |
| --- | --- | --- | --- | --- | --- | --- |
| requests | 20 | 1.67 s | 1.94 s | 2.15 s | 33.3 s | 0 |
| click | 17 | 3.61 s | 4.22 s | 4.40 s | 61.4 s | 0 |
| flask | 21 | 2.57 s | 2.55 s | 2.95 s | 54.1 s | 0 |
| rich | 15 | 9.85 s | 10.18 s | 11.50 s | 147.7 s | 0 |
| pydantic | 20 | 10.49 s | 8.59 s | 17.40 s | 209.7 s | 0 |
| **合计** | **93** | **5.44 s** | — | — | **506.2 s** | **0** |

- 耗时为单次 `extract_snapshot` 调用（含读取文件、双后端之一的解析、继承物化、符号表构建与 JSON 写入），
  在 Windows 11 笔记本上单进程测得；同一机器上不同轮次会有明显波动，上表为最终一轮的
  `reports/timings.csv`。
- 耗时随项目文件数量与继承物化规模增长（pydantic 2.x 每个版本约 65~70 个模块、1500+ 符号）。
- libcst 解析失败回退 `ast` 的路径在合成测试中覆盖；真实 93 个版本全部由主后端成功解析
  （`parse_errors = 0`），未触发回退。

## 6. E5 鲁棒性

| 场景 | 行为 | 验证 |
| --- | --- | --- |
| 单文件语法错误 | 记入 `parse_errors`，其余模块继续解析并生成快照 | `test_extract_snapshot_basic_and_errors` |
| 非 UTF-8 文件 | 记录 `read` 错误，不中断 | `test_extract_str_and_encoding_error` |
| libcst 异常 | `auto` 模式回退 ast；显式 `libcst` 模式暴露错误 | `test_backend_fallback_auto` |
| 空包 / 单文件模块 / 外层包裹目录 | 正常识别或产出空模块列表 | `test_discover_modules_layouts`、`test_discover_single_module_package`、`test_normalize_root_does_not_unwrap_package` |
| 恶意 tar（`../` 路径） | 拒绝解压并抛出 `ValueError` | `test_safe_extract_rejects_path_traversal` |
| 同名基类歧义 | 不做猜测，不错误继承 | `test_ambiguous_cross_module_base_is_not_guessed` |
| 缺失版本 / 无 sdist 版本 | `corpus fetch` 记录 error 状态并继续其余版本，进程返回非零 | `test_fetch_corpus_reports_errors_and_limit`、`test_cli_corpus_fetch_failure_exit_code` |
| 空快照目录 | `report` 返回 1 并提示未找到快照 | `test_cli_report_requires_snapshots` |
