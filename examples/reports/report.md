# PyApiEvolve 开源库 API 演化分析报告

> 生成时间：2026-12-27 10:50 UTC ｜ 语料：5 个项目、93 个版本、88 个版本对 ｜ 生成工具：PyApiEvolve

**口径说明**：破坏性变更期望 MAJOR；仅新增 / 弃用期望 MINOR；其余期望 PATCH。带 `zero_major_as_minor` 策略时，0.y.z 项目把 MINOR 视为允许破坏的档位，但 PATCH 中出现破坏仍判违规。违规 = 实际版本级别低于期望级别。

## 1. 语料总览

| 项目 | 版本数 | 版本对 | API 符号（首→末） | BREAKING | DEPRECATION | COMPATIBLE | 违规数 | 违规率 | 弃用滞后均值 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| click | 17 | 16 | 522 → 617 | 32 | 5 | 94 | 4 | 25.0% | 4.67 |
| flask | 21 | 20 | 391 → 527 | 189 | 22 | 272 | 12 | 60.0% | 3.11 |
| pydantic | 20 | 19 | 930 → 1541 | 713 | 23 | 1201 | 14 | 73.7% | 10.00 |
| requests | 20 | 19 | 284 → 301 | 3 | 1 | 18 | 5 | 26.3% | — |
| rich | 15 | 14 | 585 → 840 | 109 | 1 | 384 | 7 | 50.0% | 3.00 |

![语料总览](charts/overview_projects.png)

## 2. 各项目分析

### click（17 个版本，16 个版本对）

- API 规模：522 → 617（变化 +95），公共模块 12 个
- 变更统计：BREAKING 32，DEPRECATION 5，COMPATIBLE 94，INFO 336，INTERNAL 95
- SemVer：违规版本对 4 / 16（25.0%）
- 弃用滞后：均值 4.67 个版本间隔，中位数 5.00，样本 6，截至末版本仍处于弃用状态 2 个符号

![click API 规模变化](charts/growth_click.png)

| 版本变化 | 实际 | 期望 | 违规 | BREAKING | DEPRECATION | COMPATIBLE | INFO |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 7.0 → 7.1 | minor | major | 是 | 2 | 1 | 5 | 0 |
| 7.1 → 7.1.1 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 7.1.1 → 7.1.2 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 7.1.2 → 8.0.0 | major | major | 否 | 20 | 4 | 78 | 266 |
| 8.0.0 → 8.0.1 | patch | minor | 是 | 0 | 0 | 1 | 7 |
| 8.0.1 → 8.0.2 | patch | patch | 否 | 0 | 0 | 0 | 2 |
| 8.0.2 → 8.0.3 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 8.0.3 → 8.0.4 | patch | patch | 否 | 0 | 0 | 0 | 2 |
| 8.0.4 → 8.1.0 | minor | major | 是 | 7 | 0 | 2 | 5 |
| 8.1.0 → 8.1.1 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 8.1.1 → 8.1.2 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 8.1.2 → 8.1.3 | patch | patch | 否 | 0 | 0 | 0 | 2 |
| 8.1.3 → 8.1.4 | patch | major | 是 | 3 | 0 | 8 | 46 |
| 8.1.4 → 8.1.5 | patch | patch | 否 | 0 | 0 | 0 | 6 |
| 8.1.5 → 8.1.6 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 8.1.6 → 8.1.7 | patch | patch | 否 | 0 | 0 | 0 | 0 |

![click 各版本破坏性变更](charts/breaking_click.png)

**变更热点（按模块统计公共变更数）**：

`click.core` (46) | `click.shell_completion` (24) | `click.types` (17) | `click.decorators` (14) | `click.termui` (8) | `click.testing` (6) | `click.utils` (6) | `click.parser` (5)

**典型破坏性变更（节选）**：

| 版本 | 规则 | 符号 | 说明 |
| --- | --- | --- | --- |
| 7.0 → 7.1 | R04 | click.testing.CliRunner.invoke | click.testing.CliRunner.invoke: parameter 'mix_stderr' was removed |
| 7.0 → 7.1 | R02 | click.testing.clickpkg | attribute 'click.testing.clickpkg' was removed |
| 7.1.2 → 8.0.0 | R05 | click.core.Context.forward | click.core.Context.forward: new required parameter '__cmd' |
| 7.1.2 → 8.0.0 | R05 | click.core.Context.invoke | click.core.Context.invoke: new required parameter '__callback' |
| 7.1.2 → 8.0.0 | R02 | click.core.DEPRECATED_HELP_NOTICE | attribute 'click.core.DEPRECATED_HELP_NOTICE' was removed |
| 7.1.2 → 8.0.0 | R02 | click.core.DEPRECATED_INVOKE_NOTICE | attribute 'click.core.DEPRECATED_INVOKE_NOTICE' was removed |
| 7.1.2 → 8.0.0 | R02 | click.core.Option.full_process_value | method 'click.core.Option.full_process_value' was removed |
| 7.1.2 → 8.0.0 | R02 | click.core.Parameter.full_process_value | method 'click.core.Parameter.full_process_value' was removed |

### flask（21 个版本，20 个版本对）

- API 规模：391 → 527（变化 +136），公共模块 23 个
- 变更统计：BREAKING 189，DEPRECATION 22，COMPATIBLE 272，INFO 529，INTERNAL 76
- SemVer：违规版本对 12 / 20（60.0%）
- 弃用滞后：均值 3.11 个版本间隔，中位数 2.00，样本 27，截至末版本仍处于弃用状态 11 个符号

![flask API 规模变化](charts/growth_flask.png)

| 版本变化 | 实际 | 期望 | 违规 | BREAKING | DEPRECATION | COMPATIBLE | INFO |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.0 → 1.0.2 | patch | minor | 是 | 0 | 0 | 1 | 0 |
| 1.0.2 → 1.1.0 | minor | major | 是 | 15 | 1 | 15 | 0 |
| 1.1.0 → 1.1.1 | patch | minor | 是 | 0 | 0 | 1 | 0 |
| 1.1.1 → 1.1.2 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 1.1.2 → 1.1.3 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 1.1.3 → 1.1.4 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 1.1.4 → 2.0.0 | major | major | 否 | 24 | 8 | 61 | 242 |
| 2.0.0 → 2.0.1 | patch | minor | 是 | 0 | 2 | 5 | 15 |
| 2.0.1 → 2.0.2 | patch | major | 是 | 1 | 0 | 2 | 7 |
| 2.0.2 → 2.0.3 | patch | major | 是 | 1 | 1 | 1 | 1 |
| 2.0.3 → 2.1.0 | minor | major | 是 | 10 | 1 | 1 | 14 |
| 2.1.0 → 2.1.1 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 2.1.1 → 2.1.2 | patch | patch | 否 | 0 | 0 | 0 | 1 |
| 2.1.2 → 2.1.3 | patch | major | 是 | 2 | 0 | 4 | 48 |
| 2.1.3 → 2.2.0 | minor | major | 是 | 25 | 9 | 63 | 46 |
| 2.2.0 → 2.2.5 | patch | minor | 是 | 0 | 0 | 4 | 3 |
| 2.2.5 → 3.0.0 | major | major | 否 | 109 | 0 | 102 | 99 |
| 3.0.0 → 3.0.1 | patch | minor | 是 | 0 | 0 | 4 | 52 |
| 3.0.1 → 3.0.2 | patch | patch | 否 | 0 | 0 | 0 | 1 |
| 3.0.2 → 3.0.3 | patch | major | 是 | 2 | 0 | 8 | 0 |

![flask 各版本破坏性变更](charts/breaking_flask.png)

**变更热点（按模块统计公共变更数）**：

`flask.sansio` (101) | `flask.blueprints` (77) | `flask.scaffold` (74) | `flask.json` (41) | `flask.app` (40) | `flask.typing` (34) | `flask.helpers` (31) | `flask.cli` (25)

**典型破坏性变更（节选）**：

| 版本 | 规则 | 符号 | 说明 |
| --- | --- | --- | --- |
| 1.0.2 → 1.1.0 | R02 | flask.Session | reexport 'flask.Session' was removed |
| 1.0.2 → 1.1.0 | R05 | flask.cli.run_command | flask.cli.run_command: new required parameter 'extra_files' |
| 1.0.2 → 1.1.0 | R10 | flask.helpers.get_flashed_messages | flask.helpers.get_flashed_messages: default of 'category_filter' changed '[]' -> '()' |
| 1.0.2 → 1.1.0 | R02 | flask.json_available | attribute 'flask.json_available' was removed |
| 1.0.2 → 1.1.0 | R08 | flask.jsonify | flask.jsonify: symbol kind changed from attribute to reexport |
| 1.0.2 → 1.1.0 | R09 | flask.sessions.SessionMixin | flask.sessions.SessionMixin: base class(es) removed: MutableMapping |
| 1.0.2 → 1.1.0 | R02 | flask.signals.signals_available | attribute 'flask.signals.signals_available' was removed |
| 1.0.2 → 1.1.0 | R04 | flask.testing.make_test_environ_builder | flask.testing.make_test_environ_builder: parameter 'app' was removed |

### pydantic（20 个版本，19 个版本对）

- API 规模：930 → 1541（变化 +611），公共模块 70 个
- 变更统计：BREAKING 713，DEPRECATION 23，COMPATIBLE 1201，INFO 108，INTERNAL 858
- SemVer：违规版本对 14 / 19（73.7%）
- 弃用滞后：均值 10.00 个版本间隔，中位数 10.00，样本 9，截至末版本仍处于弃用状态 49 个符号

![pydantic API 规模变化](charts/growth_pydantic.png)

| 版本变化 | 实际 | 期望 | 违规 | BREAKING | DEPRECATION | COMPATIBLE | INFO |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.10.0 → 1.10.2 | patch | major | 是 | 2 | 0 | 3 | 0 |
| 1.10.2 → 1.10.4 | patch | minor | 是 | 0 | 0 | 1 | 1 |
| 1.10.4 → 1.10.5 | patch | major | 是 | 1 | 0 | 3 | 0 |
| 1.10.5 → 1.10.7 | patch | minor | 是 | 0 | 0 | 3 | 7 |
| 1.10.7 → 1.10.8 | patch | patch | 否 | 0 | 0 | 0 | 7 |
| 1.10.8 → 1.10.9 | patch | major | 是 | 1 | 0 | 0 | 0 |
| 1.10.9 → 1.10.11 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 1.10.11 → 1.10.12 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 1.10.12 → 1.10.13 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 1.10.13 → 2.0.2 | major | major | 否 | 597 | 13 | 1057 | 55 |
| 2.0.2 → 2.0.3 | patch | major | 是 | 7 | 0 | 3 | 0 |
| 2.0.3 → 2.1.1 | minor | major | 是 | 3 | 0 | 8 | 1 |
| 2.1.1 → 2.2.1 | minor | major | 是 | 1 | 0 | 1 | 0 |
| 2.2.1 → 2.3.0 | minor | major | 是 | 2 | 0 | 0 | 0 |
| 2.3.0 → 2.4.2 | minor | major | 是 | 4 | 5 | 29 | 3 |
| 2.4.2 → 2.5.3 | minor | major | 是 | 9 | 1 | 18 | 4 |
| 2.5.3 → 2.6.4 | minor | major | 是 | 37 | 2 | 22 | 3 |
| 2.6.4 → 2.7.4 | minor | major | 是 | 45 | 2 | 28 | 7 |
| 2.7.4 → 2.8.2 | minor | major | 是 | 4 | 0 | 25 | 20 |

![pydantic 各版本破坏性变更](charts/breaking_pydantic.png)

**变更热点（按模块统计公共变更数）**：

`pydantic.v1` (749) | `pydantic.types` (125) | `pydantic.fields` (123) | `pydantic.json_schema` (104) | `pydantic.errors` (102) | `pydantic.mypy` (63) | `pydantic.validators` (61) | `pydantic.functional_validators` (58)

**典型破坏性变更（节选）**：

| 版本 | 规则 | 符号 | 说明 |
| --- | --- | --- | --- |
| 1.10.0 → 1.10.2 | R02 | pydantic.networks.AnyUrl.quote | method 'pydantic.networks.AnyUrl.quote' was removed |
| 1.10.0 → 1.10.2 | R04 | pydantic.networks.stricturl | pydantic.networks.stricturl: parameter 'quote_plus' was removed |
| 1.10.4 → 1.10.5 | R02 | pydantic.utils.LimitedDict | reexport 'pydantic.utils.LimitedDict' was removed |
| 1.10.8 → 1.10.9 | R08 | pydantic.typing.StrPath | pydantic.typing.StrPath: symbol kind changed from reexport to attribute |
| 1.10.13 → 2.0.2 | R02 | pydantic.BaseSettings | reexport 'pydantic.BaseSettings' was removed |
| 1.10.13 → 2.0.2 | R02 | pydantic.ConstrainedBytes | reexport 'pydantic.ConstrainedBytes' was removed |
| 1.10.13 → 2.0.2 | R02 | pydantic.ConstrainedDate | reexport 'pydantic.ConstrainedDate' was removed |
| 1.10.13 → 2.0.2 | R02 | pydantic.ConstrainedDecimal | reexport 'pydantic.ConstrainedDecimal' was removed |

### requests（20 个版本，19 个版本对）

- API 规模：284 → 301（变化 +17），公共模块 16 个
- 变更统计：BREAKING 3，DEPRECATION 1，COMPATIBLE 18，INFO 0，INTERNAL 14
- SemVer：违规版本对 5 / 19（26.3%）
- 弃用滞后：均值 — 个版本间隔，中位数 —，样本 0，截至末版本仍处于弃用状态 4 个符号

![requests API 规模变化](charts/growth_requests.png)

| 版本变化 | 实际 | 期望 | 违规 | BREAKING | DEPRECATION | COMPATIBLE | INFO |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2.20.0 → 2.21.0 | minor | major | 是 | 1 | 0 | 1 | 0 |
| 2.21.0 → 2.22.0 | minor | patch | 否 | 0 | 0 | 0 | 0 |
| 2.22.0 → 2.23.0 | minor | patch | 否 | 0 | 0 | 0 | 0 |
| 2.23.0 → 2.24.0 | minor | patch | 否 | 0 | 0 | 0 | 0 |
| 2.24.0 → 2.25.0 | minor | patch | 否 | 0 | 0 | 0 | 0 |
| 2.25.0 → 2.25.1 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 2.25.1 → 2.26.0 | minor | major | 是 | 1 | 0 | 4 | 0 |
| 2.26.0 → 2.27.0 | minor | minor | 否 | 0 | 0 | 4 | 0 |
| 2.27.0 → 2.27.1 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 2.27.1 → 2.28.0 | minor | minor | 否 | 0 | 0 | 6 | 0 |
| 2.28.0 → 2.28.1 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 2.28.1 → 2.28.2 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 2.28.2 → 2.29.0 | minor | patch | 否 | 0 | 0 | 0 | 0 |
| 2.29.0 → 2.30.0 | minor | patch | 否 | 0 | 0 | 0 | 0 |
| 2.30.0 → 2.31.0 | minor | patch | 否 | 0 | 0 | 0 | 0 |
| 2.31.0 → 2.32.0 | minor | major | 是 | 1 | 0 | 1 | 0 |
| 2.32.0 → 2.32.1 | patch | patch | 否 | 0 | 0 | 0 | 0 |
| 2.32.1 → 2.32.2 | patch | minor | 是 | 0 | 1 | 1 | 0 |
| 2.32.2 → 2.32.3 | patch | minor | 是 | 0 | 0 | 1 | 0 |

![requests 各版本破坏性变更](charts/breaking_requests.png)

**变更热点（按模块统计公共变更数）**：

`requests.compat` (8) | `requests.utils` (4) | `requests.adapters` (3) | `requests.exceptions` (2) | `requests.packages` (2) | `requests.JSONDecodeError` (1) | `requests.check_compatibility` (1) | `requests.models` (1)

**典型破坏性变更（节选）**：

| 版本 | 规则 | 符号 | 说明 |
| --- | --- | --- | --- |
| 2.20.0 → 2.21.0 | R10 | requests.models.Response.iter_lines | requests.models.Response.iter_lines: default of 'decode_unicode' changed 'None' -> 'False' |
| 2.25.1 → 2.26.0 | R05 | requests.check_compatibility | requests.check_compatibility: new required parameter 'charset_normalizer_version' |
| 2.31.0 → 2.32.0 | R02 | requests.packages.target | attribute 'requests.packages.target' was removed |

### rich（15 个版本，14 个版本对）

- API 规模：585 → 840（变化 +255），公共模块 57 个
- 变更统计：BREAKING 109，DEPRECATION 1，COMPATIBLE 384，INFO 160，INTERNAL 92
- SemVer：违规版本对 7 / 14（50.0%）
- 弃用滞后：均值 3.00 个版本间隔，中位数 3.00，样本 1，截至末版本仍处于弃用状态 1 个符号

![rich API 规模变化](charts/growth_rich.png)

| 版本变化 | 实际 | 期望 | 违规 | BREAKING | DEPRECATION | COMPATIBLE | INFO |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 9.0.0 → 9.13.0 | minor | major | 是 | 23 | 0 | 189 | 13 |
| 9.13.0 → 10.0.0 | major | major | 否 | 20 | 0 | 47 | 6 |
| 10.0.0 → 10.16.1 | minor | major | 是 | 15 | 1 | 59 | 128 |
| 10.16.1 → 11.0.0 | major | major | 否 | 4 | 0 | 9 | 0 |
| 11.0.0 → 11.2.0 | minor | minor | 否 | 0 | 0 | 4 | 2 |
| 11.2.0 → 12.0.0 | major | major | 否 | 3 | 0 | 7 | 0 |
| 12.0.0 → 12.6.0 | minor | major | 是 | 9 | 0 | 38 | 8 |
| 12.6.0 → 13.0.0 | major | minor | 否 | 0 | 0 | 1 | 0 |
| 13.0.0 → 13.1.0 | minor | major | 是 | 23 | 0 | 10 | 0 |
| 13.1.0 → 13.3.5 | minor | major | 是 | 8 | 0 | 4 | 2 |
| 13.3.5 → 13.4.2 | minor | minor | 否 | 0 | 0 | 11 | 0 |
| 13.4.2 → 13.5.3 | minor | major | 是 | 1 | 0 | 3 | 0 |
| 13.5.3 → 13.6.0 | minor | patch | 否 | 0 | 0 | 0 | 0 |
| 13.6.0 → 13.7.1 | minor | major | 是 | 3 | 0 | 2 | 1 |

![rich 各版本破坏性变更](charts/breaking_rich.png)

**变更热点（按模块统计公共变更数）**：

`rich.console` (78) | `rich.traceback` (51) | `rich.progress` (38) | `rich.layout` (37) | `rich.pretty` (26) | `rich.segment` (21) | `rich.markdown` (20) | `rich.control` (16)

**典型破坏性变更（节选）**：

| 版本 | 规则 | 符号 | 说明 |
| --- | --- | --- | --- |
| 9.0.0 → 9.13.0 | R02 | rich.color.Color.__str__ | method 'rich.color.Color.__str__' was removed |
| 9.0.0 → 9.13.0 | R10 | rich.console.Console.out | rich.console.Console.out: default of 'highlight' changed 'True' -> 'None' |
| 9.0.0 → 9.13.0 | R10 | rich.console.Console.print | rich.console.Console.print: default of 'soft_wrap' changed 'False' -> 'None' |
| 9.0.0 → 9.13.0 | R10 | rich.console.ConsoleOptions.update | rich.console.ConsoleOptions.update: default of 'width' changed 'None' -> 'NO_CHANGE' |
| 9.0.0 → 9.13.0 | R10 | rich.console.ConsoleOptions.update | rich.console.ConsoleOptions.update: default of 'min_width' changed 'None' -> 'NO_CHANGE' |
| 9.0.0 → 9.13.0 | R10 | rich.console.ConsoleOptions.update | rich.console.ConsoleOptions.update: default of 'max_width' changed 'None' -> 'NO_CHANGE' |
| 9.0.0 → 9.13.0 | R10 | rich.console.ConsoleOptions.update | rich.console.ConsoleOptions.update: default of 'justify' changed 'None' -> 'NO_CHANGE' |
| 9.0.0 → 9.13.0 | R10 | rich.console.ConsoleOptions.update | rich.console.ConsoleOptions.update: default of 'overflow' changed 'None' -> 'NO_CHANGE' |

## 3. 规则说明

| 规则 | 类别 | 触发条件 | 级别 |
| --- | --- | --- | --- |
| R01 | 模块 | 公共模块被删除 | BREAKING |
| R02 | 符号 | 公共函数 / 类 / 方法 / 属性被删除（含变为私有） | BREAKING |
| R03 | 重命名 | 删除 + 新增且相似度达到阈值，判为疑似重命名 | BREAKING |
| R04 | 参数 | 参数被删除或改名（pos-or-kw / kw-only） | BREAKING |
| R05 | 参数 | 新增无默认值的必选参数 | BREAKING |
| R06 | 参数 | 有默认值的参数变为必选 | BREAKING |
| R07 | 参数 | 参数传递方式收窄（如 pos-or-kw → pos-only / kw-only） | BREAKING |
| R08 | 调用约定 | async ↔ sync、staticmethod / classmethod / property 互转 | BREAKING |
| R09 | 类 | 移除基类（MRO 变化） | BREAKING |
| R10 | 行为 | 默认值取值发生变化（行为级） | BREAKING |
| R11 | 弃用 | 新增 DeprecationWarning / 弃用标注 | DEPRECATION |
| R12 | 兼容 | 新增公共模块 / 类 / 函数 / 方法 / 属性 / 再导出符号 | COMPATIBLE |
| R13 | 兼容 | 新增可选参数、*args / **kwargs，或参数由必选变为可选 | COMPATIBLE |
| R14 | 类型 | 注解变化或调用方不可见的参数改名 | INFO |
| R15 | 内部 | 私有符号变化（仅统计数量，不逐条列出） | INTERNAL |

> 完整规则说明与测试映射见仓库 `docs/rules.md`。
