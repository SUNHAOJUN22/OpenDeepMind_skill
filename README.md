# OpenDeepMind_skill

[简体中文](README.zh-CN.md) · [Skill entry point](open-deep-mind/SKILL.md) · [Scientific guide](docs/scientific-guide.en.md) · [Benchmark](BENCHMARK.md) · [Cite](CITATION.cff)

![Version](https://img.shields.io/badge/version-1.3.0-1f6feb)
[![Validation](https://github.com/SUNHAOJUN22/OpenDeepMind_skill/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/SUNHAOJUN22/OpenDeepMind_skill/actions/workflows/validate.yml)

**Which observation would change the decision?** OpenDeepMind gives an AI agent a way to connect a recommendation to its evidence, explain a credible alternative and select a test that can distinguish the two.

The repository contains a portable Agent Skill and Python tools for checking claims, preparing model context and auditing evaluation records. The tools run locally with the Python standard library. Your agent host supplies the model.

## Try the included decision

A three-person team is considering microservices. Someone expects independent deployment to speed up delivery. Which part of that argument is an observation, and which part still needs a test?

With Git and Python 3.12, run the [example ledger](open-deep-mind/assets/example-ledger.json) check. It needs no API key.

```bash
git clone https://github.com/SUNHAOJUN22/OpenDeepMind_skill.git
cd OpenDeepMind_skill
python open-deep-mind/scripts/validate_ledger.py open-deep-mind/assets/example-ledger.json
```

```json
{"ok": true, "analysis_id": "architecture-001", "claims": 5, "inferences": 1, "acyclic": true}
```

The checker found five claims and one inference with no dependency cycle. Open the linked records to see how the recommendation follows from those claims.

| Record | What the example establishes |
|---|---|
| [Foundation charter](open-deep-mind/first-philosophy/example-foundation-charter.json) | A release is independent if unrelated components need no coordinated release. Count how often coordination is required. |
| [Claim ledger](open-deep-mind/assets/example-ledger.json) | `O1` records the team size. `C1` requires transaction consistency. `A1` marks the expected delivery gain as contested. |
| [Model](open-deep-mind/first-principles/example-model-contract.json) | Compare the cost of release coordination with the operating burden of separate services over the next 12 months. |
| [Decision](open-deep-mind/first-principles/example-decision-record.json) | Keep the modular monolith for now, measure coordination time and trial independent module releases. Reconsider extraction if contention persists. |

The example files contain the recommendation. The command checks structure, references, types and numerical limits. Verifying the underlying evidence and calibrating confidence require separate work.

## Use the skill with an agent

Register the complete [`open-deep-mind/` directory](open-deep-mind/) with a compatible host. Keep its subdirectories intact so [the router](open-deep-mind/SKILL.md) can load the selected method and shared checks. To inspect the context independently, run the following command from the repository root.

```bash
python open-deep-mind/scripts/prepare_context.py --route phi-p --format manifest
```

The receipt lists `first-philosophy` and `first-principles`, source SHA-256 hashes and UTF-8 byte counts. `PREPARED_NOT_EXECUTED` means the context is ready to pass to a host. Use `--format markdown` for the actual text or `--format json` for text and receipt together. The default 256 KiB budget includes source labels.

Try this request in the host with your own records attached.

> Two resin formulations were tested after different cooling histories. Decide whether the records support attributing the difference in stiffness to formulation. Separate measurements from assumptions, give the strongest competing explanation, and design a comparison that could overturn the preferred explanation. Identify the missing conditions before recommending a new formulation.

| Route | Use it when | Expected output |
|---|---|---|
| [`phi` · Φ8](open-deep-mind/first-philosophy/METHOD.md) | The outcome, evidence standard or system boundary is disputed. | Working definitions, accepted premises and blocking unknowns |
| [`p` · P9](open-deep-mind/first-principles/METHOD.md) | The decision is clear and competing mechanisms need testing. | Model, alternatives, falsifiers and a decision record |
| [`phi-p` · Φ then P](open-deep-mind/ARCHITECTURE.md) | The way the question is framed affects the model. | A qualified question and a traceable decision |
| [`triz` · T10](open-deep-mind/triz/ROUTER.md) | The user explicitly requests or accepts TRIZ for an engineering problem. | Invention candidates returned to P for feasibility and evidence checks |

The CLI requires `--triz-requested` with `--route triz`. A trade-off alone never activates TRIZ. Evaluation cases stay outside the reasoning context.

![OpenDeepMind architecture showing the three reasoning modules and the separate evaluation layer](docs/assets/ai-generated/architecture.png)

## What has been verified?

| Area | Evidence and scope |
|---|---|
| Local software | 197 regression tests passed on Linux with Python 3.12. The [workflow](.github/workflows/validate.yml) also checks all three modules, sample records, benchmark definitions, lookup tools and compilation. |
| Context preparation | All four routes produced the recorded byte counts and hashes. Redirected output was checked with ASCII, GBK, CP1252 and UTF-8 stream settings on Linux. Native Windows execution has yet to be verified for this revision. |
| TRIZ data | The [matrix register](open-deep-mind/triz/resources/matrix_anomalies.json) preserves the duplicate principle at row 19, column 9. The lookup reports the original list and a deduplicated result. This is the known validator warning. |
| Model behavior | The repository provides the evaluation design and aggregation software. No independently attested quality, cost or latency comparison is published. |

Reproduce the local checks from the repository root.

```bash
python open-deep-mind/scripts/validate_repository.py .
python -m unittest discover -s open-deep-mind/tests -p "test_*.py"
```

<details>
<summary><strong>Inspect the benchmark design and run an empty validation workspace</strong></summary>

The [benchmark definition](open-deep-mind/evals/benchmark-config.json) specifies 60 cases, split into 36 training, 12 validation and 12 holdout cases. Three configurations cover all validation cases. A fourth disables TRIZ on the two eligible validation cases. Three repetitions give $(12\times3+2)\times3=114$ expected runs.

```bash
python open-deep-mind/evals/scripts/validate_evals.py
python open-deep-mind/evals/scripts/create_workspace.py --iteration 1 --split validation --workspace ../OpenDeepMind_skill-workspace
python open-deep-mind/evals/scripts/aggregate_benchmark.py ../OpenDeepMind_skill-workspace/iteration-1
```

A fresh workspace reports `design_expected_runs=114` and `complete_runs=0`. Creation preserves existing iterations. To repeat the example, choose a new `--iteration` and update the directory number in the aggregation command. After an external runner supplies responses and grades, rerun just the aggregation command.

For a metric $z$, the comparison uses only compatible pairs $I_z$ with both values observed.

$$
\overline{\Delta z}=\frac{1}{|I_z|}\sum_{i\in I_z}(z_{L,i}-z_{R,i}).
$$

The result is `null` when the set is empty. The [evaluation contract](open-deep-mind/evals/README.md) specifies model and version checks, sampling and reasoning settings, tool access, ordered input paths and SHA-256 digests. Unversioned comparisons are flagged. A complete record set still returns `publication_ready=false` because external execution and independent review require separate attestation.

</details>

<details>
<summary><strong>Inspect the scientific model and evidence requirements</strong></summary>

![Reasoning route from question qualification to model testing and review](docs/assets/ai-generated/roadmap.png)

The [ledger schema](open-deep-mind/assets/claim-ledger.schema.json) distinguishes definitions, observations, laws, constraints, assumptions, empirical closures, values and unknowns (`D/O/L/C/A/E/V/U`). The [quality checks](open-deep-mind/references/quality-gates.md) give unresolved blockers priority over any score.

For a quantitative model, specify the measurement process and feasible domain.

$$
y=\mathcal H(x,\theta)+\epsilon,\qquad \mathcal X_f=\{x:h(x)=0,\ g(x)\le 0\}.
$$

Here $y$ is the observation, $x$ the state or decision, $\theta$ the parameters, $\mathcal H$ the observation operator and $\epsilon$ the measurement error or model discrepancy. The functions $h$ and $g$ encode equalities and inequalities. Document units, parameter sources, boundary conditions, validity limits and a test that could reject the model.

![Equilibrium model assumptions, predictions and competing explanations](docs/assets/ai-generated/algorithm.png)

For a discrete canonical ensemble at equilibrium with fixed particle count and volume, $T>0$ and a finite partition function, each microstate $i$ has energy $E_i$ and observable $A_i$. With Boltzmann constant $k_B$, $\beta E_i$ is dimensionless.

$$
\beta=(k_BT)^{-1},\quad Z=\sum_i e^{-\beta E_i},\quad p_i=\frac{e^{-\beta E_i}}{Z},\quad \langle A\rangle=\sum_i p_i A_i.
$$

$$
F=-k_BT\ln Z,\qquad S=-k_B\sum_i p_i\ln p_i.
$$

These equations illustrate a model contract for Helmholtz free energy $F$ and thermodynamic entropy $S$. Numerical solving requires an external solver. A cross-scale prediction also needs a mapping, its information loss and a validation domain. See the [scientific guide](docs/scientific-guide.en.md) and [Tong's statistical physics notes](https://www.damtp.cam.ac.uk/user/tong/statphys/statmechhtml/S1.html).

</details>

<details>
<summary><strong>Explore related research projects</strong></summary>

![Proposed interfaces between seven independent research projects](docs/assets/ai-generated/seven-repo-roadmap.png)

The dotted lines show proposed interfaces. Each exchange needs explicit units, provenance and acceptance checks. The [research archive](research/README.md) records historical results and reproduction limits. The [illustration record](docs/assets/ai-generated/README.md) documents the AI-generated conceptual figures.

</details>

## Release files and attribution

The [release version](VERSION) and [citation](CITATION.cff) apply to [`open-deep-mind/`](open-deep-mind/). The [repository-local adapter](.agents/skills/open-deep-mind/SKILL.md) carries its own metadata from the [V16 integration](https://github.com/SUNHAOJUN22/OpenDeepMind_skill/commit/a68c17d1e3f8939d780c078ddfe5191bdff977ad). Use the release directory and [module registry](open-deep-mind/MODULES.json) when installing or citing this skill.

Original code is licensed under Apache-2.0 and original documentation and figures under CC BY 4.0. See the [license](LICENSE.md), [third-party notices](NOTICE.md) and [TRIZ MIT notice](open-deep-mind/triz/VENDORED_LICENSE.md). This independent project has no affiliation with or endorsement from Google DeepMind, OpenAI, Anthropic, MATRIZ, the Altshuller Institute or the referenced maintainers.

[Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Reporting issues safely](SECURITY.md) · [Validation history](docs/acceptance-repair.md)
