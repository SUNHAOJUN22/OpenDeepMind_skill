# OpenDeepMind_skill

[English](README.md) · [技能入口](open-deep-mind/SKILL.md) · [科学指南](docs/scientific-guide.zh-CN.md) · [评测设计](BENCHMARK.md) · [引用信息](CITATION.cff)

![版本](https://img.shields.io/badge/version-1.3.0-1f6feb)
[![自动检查](https://github.com/SUNHAOJUN22/OpenDeepMind_skill/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/SUNHAOJUN22/OpenDeepMind_skill/actions/workflows/validate.yml)

**什么样的观测结果会让我们改变判断？** OpenDeepMind 帮助 AI 智能体梳理一项建议依赖的证据和假设，提出有竞争力的另一种解释，并设计能区分两种解释的试验。

项目提供一个可移植的 Agent Skill，以及检查论断与推理关系、准备模型上下文、核对评测记录的 Python 工具。本地工具只用 Python 标准库。推理模型由使用该技能的智能体平台提供。

## 用示例检查一份决策记录

一个三人开发团队正在考虑拆分微服务。团队希望独立发布能缩短交付周期。这项判断中，哪些已经有证据，哪些还需要验证？

安装 Git 和 Python 3.12 后，运行下列命令检查[示例论断记录](open-deep-mind/assets/example-ledger.json)。这个步骤无需 API 密钥。

```bash
git clone https://github.com/SUNHAOJUN22/OpenDeepMind_skill.git
cd OpenDeepMind_skill
python open-deep-mind/scripts/validate_ledger.py open-deep-mind/assets/example-ledger.json
```

```json
{"ok": true, "analysis_id": "architecture-001", "claims": 5, "inferences": 1, "acyclic": true}
```

检查结果显示，示例包含 5 条论断和 1 条推理，依赖关系中没有循环。沿着下面四份记录，可以看到团队怎样从已知事实走到下一步行动。

| 记录 | 示例中的关键信息 |
|---|---|
| [问题界定](open-deep-mind/first-philosophy/example-foundation-charter.json) | 一个组件可以发布，其他无关组件无需配合发布，才算独立发布。统计需要跨组件协调的发布占比。 |
| [论断与依据](open-deep-mind/assets/example-ledger.json) | `O1` 记录团队有三人。`C1` 规定核心事务必须保持强一致性。`A1` 将“拆分能加快交付”列为尚有争议的假设。 |
| [模型与约束](open-deep-mind/first-principles/example-model-contract.json) | 在未来 12 个月的时间尺度上，比较发布协调成本与独立运维多个服务的负担。 |
| [决策与复审](open-deep-mind/first-principles/example-decision-record.json) | 先保留模块化单体架构，记录发布协调耗时，试行模块独立发布。若发布冲突仍然突出，再评估是否拆分服务。 |

示例文件中已经写入决策。命令检查字段、引用、数值范围和依赖关系。证据是否属实、置信度是否经过校准，需要结合原始材料另行判断。

## 如何接入智能体

将完整的 [`open-deep-mind/` 目录](open-deep-mind/) 注册到兼容 Agent Skills 的平台，保留子目录结构，供[技能入口](open-deep-mind/SKILL.md)按任务读取方法和共用检查项。要先核对本次准备了哪些文件，可在仓库根目录执行下列命令。

```bash
python open-deep-mind/scripts/prepare_context.py --route phi-p --format manifest
```

输出列出 `first-philosophy` 和 `first-principles` 两个模块，以及各源文件的 SHA-256 和 UTF-8 字节数。`PREPARED_NOT_EXECUTED` 表示上下文已备好，尚未调用模型。改用 `--format markdown` 可以直接读取正文，`--format json` 同时返回正文和清单。默认上限为 256 KiB，包含来源标签。

以材料研究为例，附上自己的实验记录后，可以这样向智能体提问。

> 两种树脂配方的试样经历了不同的冷却过程。现有数据能否支持将刚度差异归因于配方？请分列实测结果和假设，提出最有竞争力的另一种解释，设计一组能推翻首选解释的对照试验。给出新配方建议前，先说明还缺哪些测试条件。

| 路线 | 适用情形 | 预期输出 |
|---|---|---|
| [`phi` · 第一哲学 Φ8](open-deep-mind/first-philosophy/METHOD.md) | 研究对象、证据标准或系统边界仍有争议 | 工作定义、可接受的前提和影响判断的未知项 |
| [`p` · 第一性原理 P9](open-deep-mind/first-principles/METHOD.md) | 目标明确，需要区分不同机制 | 模型、备选解释、证伪条件与决策记录 |
| [`phi-p` · 先 Φ 后 P](open-deep-mind/ARCHITECTURE.md) | 问题的界定方式会影响模型选择 | 经审查的问题定义，以及可追溯到证据的判断 |
| [`triz` · 工程发明 T10](open-deep-mind/triz/ROUTER.md) | 用户明确要求或接受对工程问题使用 TRIZ | 候选方案，交回 P 模块检查可行性与证据 |

命令行选择 `--route triz` 时须同时提供 `--triz-requested`。发现性能权衡不会自动启用 TRIZ。评测案例始终与推理上下文分开。

![OpenDeepMind 的三个推理模块与独立评测层](docs/assets/ai-generated/architecture.png)

## 已验证到什么程度

| 范围 | 证据与边界 |
|---|---|
| 本地软件 | Linux、Python 3.12 环境下 197 项回归测试全部通过。[自动检查流程](.github/workflows/validate.yml)还覆盖三个模块、示例记录、评测定义、查询工具和编译。 |
| 上下文准备 | 四条路线实际输出的字节数及哈希均与清单相符。Linux 下分别设置 ASCII、GBK、CP1252 和 UTF-8，重定向结果一致。当前修订版尚未在原生 Windows 环境实测。 |
| TRIZ 数据 | [矩阵异常记录](open-deep-mind/triz/resources/matrix_anomalies.json)保留第 19 行第 9 列的重复原理编号。查询工具同时显示原始记录和去重结果。校验时会提示这条已知警告。 |
| 模型表现 | 仓库提供评测设计和汇总程序。尚无经独立核验并公开的推理质量、成本或延迟对比结果。 |

在仓库根目录执行以下命令，可复查软件验证结果。

```bash
python open-deep-mind/scripts/validate_repository.py .
python -m unittest discover -s open-deep-mind/tests -p "test_*.py"
```

<details>
<summary><strong>检查评测设计，运行一个空白验证工作区</strong></summary>

[评测方案](open-deep-mind/evals/benchmark-config.json)有 60 个案例，其中训练集 36 个、验证集 12 个、留出集 12 个。三种配置覆盖全部验证案例，第四种配置仅在 2 个适用案例中禁用 TRIZ 做消融对照。每项重复 3 次，验证集共需 $(12\times3+2)\times3=114$ 次运行。

```bash
python open-deep-mind/evals/scripts/validate_evals.py
python open-deep-mind/evals/scripts/create_workspace.py --iteration 1 --split validation --workspace ../OpenDeepMind_skill-workspace
python open-deep-mind/evals/scripts/aggregate_benchmark.py ../OpenDeepMind_skill-workspace/iteration-1
```

新建工作区的输出应为 `design_expected_runs=114`、`complete_runs=0`。程序保留已有工作区。再次创建时请同步修改 `--iteration` 参数和汇总命令中的目录编号。外部执行器填入回答和评分记录后，只需重新运行汇总命令。

对于指标 $z$，设 $I_z$ 为执行条件可比且两侧均有观测值的配对集合。两种配置的平均差值为

$$
\overline{\Delta z}=\frac{1}{|I_z|}\sum_{i\in I_z}(z_{L,i}-z_{R,i}).
$$

没有有效配对时返回 `null`。[评测规则](open-deep-mind/evals/README.md)列明模型版本、采样与推理设置、工具权限、输入路径顺序和 SHA-256 的匹配要求。程序单列缺少模型版本信息的配对。材料齐全时仍保留 `publication_ready=false`，实际执行和独立评分需要另行核验。

</details>

<details>
<summary><strong>查看科学建模与证据要求</strong></summary>

![从问题界定、模型检验到复审的技术路线](docs/assets/ai-generated/roadmap.png)

[论断记录规范](open-deep-mind/assets/claim-ledger.schema.json)区分定义、观测、定律、约束、假设、经验闭合关系、价值判断和未知项，分别记为 `D/O/L/C/A/E/V/U`。[质量检查](open-deep-mind/references/quality-gates.md)要求优先处理足以阻止结论成立的问题。

定量建模需要明确观测过程和可行域。

$$
y=\mathcal H(x,\theta)+\epsilon,\qquad \mathcal X_f=\{x:h(x)=0,\ g(x)\le 0\}.
$$

其中，$y$ 为观测值，$x$ 为状态或决策变量，$\theta$ 为参数，$\mathcal H$ 为观测算子，$\epsilon$ 为测量误差或模型偏差。$h$ 和 $g$ 分别给出等式与不等式约束。还需说明单位、参数来源、边界条件、适用范围，以及什么试验结果会推翻模型。

![平衡系综的假设、预测与竞争解释](docs/assets/ai-generated/algorithm.png)

以离散正则系综为例。粒子数和体积固定，体系处于热平衡，$T>0$，配分函数有限。微观态 $i$ 的能量和观测量分别为 $E_i$、$A_i$。$k_B$ 为玻尔兹曼常数，$\beta E_i$ 无量纲。

$$
\beta=(k_BT)^{-1},\quad Z=\sum_i e^{-\beta E_i},\quad p_i=\frac{e^{-\beta E_i}}{Z},\quad \langle A\rangle=\sum_i p_i A_i.
$$

$$
F=-k_BT\ln Z,\qquad S=-k_B\sum_i p_i\ln p_i.
$$

这些关系式示范如何写清亥姆霍兹自由能 $F$ 和热力学熵 $S$ 的计算前提。数值计算需接入外部求解器。跨尺度预测还要说明尺度映射、信息损失和验证范围。详见[科学指南](docs/scientific-guide.zh-CN.md)及 [Tong 统计物理讲义](https://www.damtp.cam.ac.uk/user/tong/statphys/statmechhtml/S1.html)。

</details>

<details>
<summary><strong>查看相关研究项目</strong></summary>

![七个独立研究项目之间的拟议接口](docs/assets/ai-generated/seven-repo-roadmap.png)

虚线表示拟议接口。每项数据交换都需要明确单位、来源和验收要求。[研究归档](research/README.md)记录历史结果及复现条件。[插图记录](docs/assets/ai-generated/README.md)说明各幅 AI 生成概念图的来源。

</details>

## 发行目录与引用

[发行版本](VERSION)和[引用信息](CITATION.cff)对应 [`open-deep-mind/`](open-deep-mind/) 目录。[仓库内适配器](.agents/skills/open-deep-mind/SKILL.md)使用 [V16 接入工作](https://github.com/SUNHAOJUN22/OpenDeepMind_skill/commit/a68c17d1e3f8939d780c078ddfe5191bdff977ad)引入的单独元数据。安装和引用本项目时，以正式发行目录和[模块注册表](open-deep-mind/MODULES.json)为准。

原创代码采用 Apache-2.0，原创文档和插图采用 CC BY 4.0。详细适用范围见[许可证](LICENSE.md)、[第三方声明](NOTICE.md)和 [TRIZ 的 MIT 声明](open-deep-mind/triz/VENDORED_LICENSE.md)。本项目独立维护，与 Google DeepMind、OpenAI、Anthropic、MATRIZ、Altshuller Institute 及所引用项目的维护者无隶属或背书关系。

[更新记录](CHANGELOG.md) · [参与贡献](CONTRIBUTING.md) · [安全问题报告](SECURITY.md) · [验证记录](docs/acceptance-repair.md)
