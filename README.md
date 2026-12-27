# PyApiEvolve

> 基于 `libcst` / `ast` 的 Python 开源库 **API 演化与破坏性变更分析工具**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)

PyApiEvolve 读取开源库相邻发布版本的源码（PyPI sdist 或本地源码目录），自动抽取公开 API 快照，
识别破坏性变更、弃用与兼容性变化，并与语义化版本（SemVer）声明对账，最终输出可离线查看的
HTML / Markdown / CSV 演化报告。

- 语料基准：**5 个流行 Python 库、93 个版本、88 个版本对**
- 示例报告：[`examples/reports/index.html`](examples/reports/index.html)（单文件、自包含、离线可打开）
- 规则与测试映射：[`docs/rules.md`](docs/rules.md) ｜ 设计与评估：[`docs/design.md`](docs/design.md)、[`docs/evaluation.md`](docs/evaluation.md)

## 功能特性

- **公开 API 快照提取**：模块 / 类 / 函数 / 方法 / 属性 / 再导出符号，完整建模参数种类
  （`posonly`、`pos_or_kw`、`*args`、`kwonly`、`**kwargs`）、默认值、注解、`async`、装饰器、
  基类、弃用标记与源码行号。
- **双解析后端**：以 `libcst` 为主后端，解析失败时自动回退到标准库 `ast`；两者输出结构一致，
  并可用于对比实验。
- **公共性判定**：`__all__` 优先（含懒加载 / `TYPE_CHECKING` 下导出的名字）；无 `__all__` 时
  包 `__init__` 中的相对导入视为再导出；类成员区分 `property` / `staticmethod` / `classmethod`
  与魔术方法白名单。
- **继承解析**：在同一模块或同一顶层包内解析基类，物化继承的 `__init__` 参数与成员
  （包括私有基类与跨模块基类），避免把"方法移到基类"误报为删除。
- **分级变更规则 R01–R15**：破坏性变更 / 弃用 / 兼容新增 / 类型信息 / 内部变更五级，
  覆盖符号增删、参数删改、默认值、基类、调用约定、注解等。
- **重命名启发式**：对同作用域"删除 + 新增"符号按参数 Jaccard、签名相似度、docstring 相似度
  评分，达到阈值时折叠为疑似重命名。
- **SemVer 对账**：根据变更推导最低期望级别，与版本号实际变化比较；支持 `0.y.z` 项目策略，
  计算违规率与"弃用滞后"（deprecated → removed 跨越的版本数）。
- **离线报告**：Markdown、CSV、`changes.json` 与自包含 HTML（内联 CSS、base64 图表，无 CDN）。
- **语料抓取**：按 `corpus.toml` 从 PyPI 镜像下载并缓存 sdist，支持清华 / 阿里云等镜像的 URL 重写。

## 安装

需要 Python 3.10+。

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

依赖：`libcst`、`matplotlib`、`packaging`；开发依赖：`pytest`。

## 快速开始

```bash
# 1) 抓取语料（可选用 --project / --limit / --index-url）
pyapievolve corpus fetch corpus.toml -o data/corpus

# 2) 提取某版本快照
pyapievolve collect data/corpus/click/versions/7.1.2/click-7.1.2 \
    --project click --version 7.1.2 -o snapshots

# 3) 相邻版本对比（终端 Markdown；-o out.json 或 --format json 输出 JSON）
pyapievolve diff snapshots/click/7.1.2.json snapshots/click/8.0.0.json
pyapievolve diff snapshots/click/8.0.0.json snapshots/click/8.1.0.json -o diff.json

# 4) 聚合整个快照目录生成报告
pyapievolve report snapshots -o reports
```

一键复现语料实验（下载 → 提取 → 报告 + 耗时统计）：

```bash
python scripts/run_benchmark.py
```

输出位于 `reports/`：`report.md`、`index.html`、`metrics.csv`、`changes.json`、`charts/`、`timings.csv`。

### collect 参数说明

`collect SOURCE --project X --version V [-o OUT] [--config FILE] [--backend auto|libcst|ast]`

- `SOURCE` 支持 `src/` 布局、普通包布局、单文件模块以及外层包裹的 sdist 目录。
- `-o` 为 `.json` 文件时直接写入该文件；为目录时写入 `<dir>/<project>/<version>.json`；
  省略时默认 `snapshots/<project>/<version>.json`。
- 解析失败的文件不会中断流程，会记录到快照的 `parse_errors` 中。

### 配置

参见 [`pyapi.toml.example`](pyapi.toml.example)，通过 `--config pyapi.toml` 传入：

```toml
[extract]
ignore_dirs = ["tests", "docs", "examples"]
public_dunders = ["__call__", "__enter__", "__exit__"]
backend = "auto"

[diff]
rename_detection = true
rename_threshold = 0.7
zero_major_as_minor = true

[corpus]
index_url = "https://pypi.tuna.tsinghua.edu.cn/pypi"
```

## 规则摘要

完整定义、判定口径与对应测试见 [`docs/rules.md`](docs/rules.md)。

| 规则 | 级别 | 说明 |
| --- | --- | --- |
| R01 / R02 | BREAKING | 公共模块 / 公共符号被删除（含移出 `__all__`、变为私有） |
| R03 | BREAKING | 疑似重命名（相似度 ≥ 阈值） |
| R04–R07 | BREAKING | 参数删除 / 改名、新增必选参数、默认值被移除、参数传递方式收窄 |
| R08–R10 | BREAKING | `async`/描述符切换、基类移除、默认值变化 |
| R11 | DEPRECATION | 新增弃用标记（`warnings.warn(..., DeprecationWarning)`、装饰器、docstring） |
| R12 / R13 | COMPATIBLE | 新增公共符号 / 新增可选参数或参数放宽 |
| R14 | INFO | 注解变化或调用方不可见的参数改名 |
| R15 | INTERNAL | 私有符号增减（仅统计数量） |

**SemVer 对账**：存在 BREAKING → 期望 MAJOR；仅 DEPRECATION / COMPATIBLE → 期望 MINOR；
其余 → 期望 PATCH。`zero_major_as_minor = true` 时，`0.y.z` 项目把 MINOR 视为允许破坏的档位，
但 PATCH 中出现破坏仍判违规。实际级别低于期望级别即为违规。

## 实测结果（93 个版本，88 个版本对）

| 项目 | 版本数 | 版本对 | API 符号（首→末，含继承成员） | BREAKING | DEPRECATION | COMPATIBLE | 违规数 | 违规率 | 弃用滞后均值 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| click | 17 | 16 | 522 → 617 | 32 | 5 | 94 | 4 | 25.0% | 4.67 |
| flask | 21 | 20 | 391 → 527 | 189 | 22 | 272 | 12 | 60.0% | 3.11 |
| pydantic | 20 | 19 | 930 → 1541 | 713 | 23 | 1201 | 14 | 73.7% | 10.00 |
| requests | 20 | 19 | 284 → 301 | 3 | 1 | 18 | 5 | 26.3% | — |
| rich | 15 | 14 | 585 → 840 | 109 | 1 | 384 | 7 | 50.0% | 3.00 |

- 提取阶段 **0 个解析失败**；单版本平均耗时 1.7 s（requests）～10.5 s（pydantic），
  93 个版本累计约 8.4 分钟（Windows 11 笔记本，单进程，含继承解析与 JSON 写入）。
- 评估细节、典型案例核对（click 7.1.2→8.0.0、flask 1.1.4→2.0.0、pydantic 1.10.13→2.0.2）
  与已知误差分析见 [`docs/evaluation.md`](docs/evaluation.md)。

## 项目结构

```
pyapi-evolve/
├── src/pyapi_evolve/
│   ├── cli.py              # 命令行入口 (collect / diff / report / corpus fetch)
│   ├── config.py           # TOML 配置
│   ├── model.py            # Snapshot / Symbol / Change / ChangeSet / SemVer 基础函数
│   ├── extract/            # 源码发现 + libcst / ast 双后端 + 继承解析
│   ├── diff/               # 规则引擎、重命名启发式、弃用与 SemVer 对账
│   ├── history/            # PyPI sdist 抓取缓存、Git 辅助（P1）
│   └── report/             # 指标聚合、matplotlib 图表、Markdown/HTML/CSV 渲染
├── tests/                  # pytest 测试（合成项目夹具，116 个测试函数 / 119 个用例）
├── scripts/run_benchmark.py
├── corpus.toml             # 评估语料与版本清单
├── examples/               # 示例报告与 diff 输出
└── docs/                   # 规则、设计、评估文档
```

## 测试

```bash
pytest -q
```

测试全部基于临时创建的合成包，不依赖网络与真实语料；覆盖双后端一致性、公共性判定、
再导出、继承解析、R01–R15 每条规则的正反例、重命名阈值与文档相似度守卫、SemVer 各分支
（含 `0.y.z` 策略）、报表渲染、CLI 与本地 HTTP 模拟的 sdist 下载 / 缓存 / 路径穿越防护。

## 已知限制

- 仅分析**静态语法层面的 API**：运行时类型检查、行为语义、序列化格式、依赖版本约束等不在范围。
- 跨发行版或经别名导入的基类无法解析（仅解析同模块 / 同顶层包内无歧义的同名基类）。
- 重命名启发式基于签名与 docstring 相似度，可能漏检或把位置相邻的增删误判为改名；
  同时增删多个同类型参数时，"改名"提示可能对应错误的参数配对。
- 通过 `**kwargs` 兼容旧参数名的"软弃用"仍会被 R04 报为参数改名（工具只看签名）。
- 复合语句（`if` / `try`）中的顶层定义默认不提取。
- 对 `0.y.z` 项目的违规判定依赖策略开关，不同维护者对 SemVer 的理解可能存在差异。

## 许可证

[MIT](LICENSE) © 2026 PyApiEvolve contributors
