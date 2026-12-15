# Changelog

## [1.3.0] — 2026-10-29

- Add an optional standard-library context preparation CLI with an explicit route, mandatory TRIZ declaration, shared quality gate, source hashes and bounded context bytes. It reads no evaluation data and reports preparation separately from model execution.
- Add nearest-rank P50/P95 token and latency observations, descriptive route groups, and optional cost records with currency/basis/pricing-snapshot identity. Missing costs remain missing; incompatible costs cannot produce paired savings. Existing quality and publication gates remain in force. Real model comparisons are not yet measured.

- Preserve the three canonical method protocols, explicit-only TRIZ activation, benchmark case set, train/validation/holdout split and pinned external baseline. This software version does not publish model-quality, token-saving or cost-saving scores.

## Unreleased — artifact integrity and bilingual delivery

- Count missing and blank model snapshot IDs as unverified in descriptive comparisons. Report observed judge sample counts for individual means and paired differences so a missing judgment cannot appear to cover a full comparison.
- Check the official [benchmark design](open-deep-mind/evals/README.md#5-workspace-and-run-artifact-contract) independently of its manifest. A validation workspace with one omitted slot previously passed at 113 runs. CLI regressions cover missing and extra slots, split changes, grading repetition mismatches and red-blocker accounting. Legacy slot lists retain local completeness under `custom`. Investigate inconsistent records before comparing results. Existing cases, weights, baseline pin and publication authority are unchanged.
- Verify the declared experiment arms, scopes and pinned baseline in the definition validator. A comparison could previously name the correct experiment yet compare an arm with itself. Mutation tests also exercise malformed IDs, fractional repetitions and duplicate assertions.
- Emit UTF-8 context bytes matching the preparation receipt on redirected streams. Reject blank required resources and malformed or excessively nested registry data before preparing context. Hosts using a local code page should decode the stream as UTF-8. CLI tests compare byte counts and SHA-256 under a legacy output encoding.
- Prioritize the largest decision-relevant weighted shortfall after resolving red blockers. The previous [revision rule](open-deep-mind/references/quality-gates.md#5-revision-algorithm) could select a fully satisfied four-point dimension ahead of evidence quality with 5.6 points still available. The worked check distinguishes possible score gain from the value of a new experiment. Scoring weights and thresholds stay unchanged.

- Reject benchmark runs outside their configuration's declared case categories before counting completeness, individual metrics or paired comparisons; preserve valid categories, source artifacts and the independent publication gate.
- Reject conflicting SHA-256 declarations for the same literal benchmark input path before admitting run metrics or paired observations; preserve consistent duplicates, distinct paths, ordering and original evidence.
- Rebuild bilingual entry READMEs and scientific guides with four complete AI PNG schematics, source-linked equations and separate software/model/attestation boundaries.

- Reuse the expected-slot membership set in `publication_decision`, eliminating quadratic repeated set construction while preserving missing/duplicate/orphan diagnostics, completeness and publication authority. Add an independent multiset oracle, large-inventory checks and a deterministic hash-work regression.
- Rebuild both READMEs around executable entrypoints, distinguish candidate from accepted benchmark pairs, document nearest-rank quantiles and source-bound mathematical contracts, and embed matching-language AI concept artwork with font-independent labels and provenance.

- Match claim-ledger source, owner, review date and decision uncertainty validation to their declared string types; reject an explicit null decision while preserving omitted optional fields and extension metadata. These are structural checks, not verification of evidence truth or completeness.
- Correct the P9 sample-information formula to optimize posterior expected utility before averaging over future observations; distinguish the perfect-information upper bound, include exact finite decision examples, and account for study costs. This repairs a mathematical method contract, not a measured model-performance result.
- Require TRIZ benchmark records to list First Principles validation so incomplete concept-only runs cannot count toward benchmark metrics.
- Require each local benchmark-skill route's modules to be present in `loaded_modules` before counting the run; preserve no-skill and external-skill baseline semantics.
- Reject benchmark records that contradict forced routes or disabled modules before counting completeness, configuration metrics or paired comparisons; retain path-specific diagnostics and original artifacts.
- Align the repository-local Skill adapter with the canonical C Constraint and E Empirical closure / estimate proposition types; this corrects a textual contract mismatch, not a measured model failure.
- Prevent aggregate report destinations from replacing the workspace manifest or case evidence, including parent-directory aliases; keep reports elsewhere refreshable.

- Exclude known model/version mismatches from paired benchmark metrics while preserving individual observations; expose candidate, excluded and unversioned pair counts.
- Require declared execution-condition parity (sampling/reasoning settings, tool access, input-file hashes) before including runs in paired benchmark deltas or wins; retain individual metrics for excluded pairs.
- Bind aggregate and paired verdicts to consistent assertion evidence and recorded TRIZ activation.
- Reject unsafe counters, malformed/nested JSON, duplicate assertions and orphan artifacts.
- Require explicit red-blocker and module-leakage grading status; reject workspace symlink artifacts and write aggregate reports atomically without following output links.
- Match claim-ledger defeaters item validation to the declared string-array schema.
- Align compatibility claim types and keep artifact completeness separate from publication authority.
- Add public-entrypoint regressions and activate previously uncollected v16 tests.
- Build benchmark iterations in a temporary sibling directory and publish only after all files are written, so interrupted creation can be retried without adopting partial artifacts.
- Publish benchmark iterations with an atomic no-replace rename so a concurrent creator's empty destination is preserved.
- Rewrite Chinese/English README with source-linked mathematical contracts and matching-language concept artwork.
- Migration and validation details: [acceptance repair](docs/acceptance-repair.md).


All notable changes are documented here.

## [Unreleased] — Behavioral benchmark

### Added

- Added `open-deep-mind/evals/` as a separate evaluation layer; it evaluates Φ/P/TRIZ behavior but is not a fourth reasoning module.
- Added an initial **60-case** benchmark covering routing, First Philosophy, First Principles, Dual Engine, explicit TRIZ, and TRIZ near-miss/anti-trigger behavior.
- Added fixed benchmark splits: **36 train / 12 validation / 12 holdout**.
- Added four reproducible configurations:
  - no skill;
  - commit-pinned `awesome-skills/first-principles-skill`;
  - production `opendeepmind_full` with explicit-only TRIZ;
  - `opendeepmind_no_triz_ablation` on the same explicit-TRIZ cases to measure TRIZ module contribution.
- Added three declared paired comparisons: full vs no skill, full vs pinned first-principles baseline, and full vs no-TRIZ ablation on `triz-positive` cases.
- Added schemas for eval definitions, run records, grading artifacts, and aggregated benchmark output.
- Added a semantic/blind-pairwise grading rubric and explicit red-blocker policy.
- Added dependency-free scripts for benchmark-definition validation, workspace creation, and result aggregation.
- Workspace manifests now enumerate every expected run slot; missing run/grading artifacts block `publication_ready`.
- Added OpenDeepMind-specific metrics including TRIZ false-activation rate, module-leakage rate, routing accuracy, rival-model coverage, falsifier coverage, tokens, and duration.
- Added paired common-case/repetition deltas for quality, tokens, and duration.
- Added regression coverage proving an empty validation workspace has 114 expected slots and cannot be publication-ready.
- CI now validates the authored benchmark definitions on every push/pull request.

### Publication status

- **No benchmark score is published yet.** The framework and cases are committed, but a benchmark-result release will not be declared until real model runs, raw artifacts, graders, and reproducible aggregate results exist.

## [1.2.0] — 2026-08-10

### Architecture

- Refactored OpenDeepMind into three physically isolated canonical modules:
  - `open-deep-mind/first-philosophy/`
  - `open-deep-mind/first-principles/`
  - `open-deep-mind/triz/`
- Added `open-deep-mind/ARCHITECTURE.md`, `open-deep-mind/MODULES.json`, and root `VERSION`.
- Converted root `FIRST_PHILOSOPHY.md`, `FIRST_PRINCIPLES.md`, and `TRIZ_ENGINEERING.md` into thin compatibility aliases.
- Rewrote `SKILL.md` as a progressive-disclosure router rather than a duplicate method body.

### First Philosophy

- Added canonical `first-philosophy/METHOD.md`, module manifest, README, Foundation Charter schema, valid fixture, and isolated validator.
- Enforced **Φ8 = Φ0..Φ7** and prohibited TRIZ dependency from the First Philosophy method body.

### First Principles

- Added canonical `first-principles/METHOD.md`, module manifest, README, model-contract and decision-record schemas, fixtures, and isolated validator.
- Corrected the historical protocol-numbering inconsistency: **P9 now means exactly P1..P9**. Former derivation and falsification passes are combined into P8A/P8B under the ninth-stage contract.
- Enforced no embedded/automatic TRIZ procedure in the canonical First-Principles method body.

### TRIZ

- Added canonical `triz/ROUTER.md` and `triz/module.json`; **T10 now means exactly T1..T10**.
- Preserved explicit-only activation and mandatory return to First-Principles validation.
- Added deterministic Standard Inventive Solution lookup.
- Added `matrix_anomalies.json` and normalized documented matrix-transcription duplicate IDs at lookup time while preserving raw vendored data for provenance.
- Hardened TRIZ validation for activation, protocol numbering, matrix structure/anchors/anomalies, 39 parameters, 40 principles, 76 SIS class distribution, ARIZ parts, deterministic tools, and subsystem map.

### Validation and maintenance

- Upgraded repository validation from file/syntax checks to architecture/version/module/alias/link checks and execution of all module validators.
- Added HTML `src`/`href` local-link checking in addition to Markdown links.
- Made SVG asset counting recursive.
- Upgraded the proposition-ledger validator with forward-reference handling, ID collision checks, and dependency-cycle detection.
- Added cross-module `unittest` regression coverage, including matrix anchors, known matrix anomaly normalization, SIS lookup, and cyclic-ledger rejection.
- Expanded CI to run all module validators, repository/ledger validation, deterministic lookups, tests, and Python compilation.
- Updated README files, AGENTS, CONTRIBUTING, CITATION, version/provenance documentation, and licensing boundaries.
- Removed TRIZ from all default domain routes; canonical TRIZ is now reachable only through the explicit engineering route.

## [1.1.0] — 2026-08-09

### Added

- Separate optional TRIZ engineering-invention module with explicit activation gate.
- Modern TRIZ problem-identification layer: function analysis, flow analysis, CECA, trimming, feature transfer, innovative benchmarking, multi-screen analysis, and key-problem routing.
- Complete classical contradiction layer: 39 engineering parameters, 40 inventive principles, full 39×39 contradiction-matrix transcription, engineering/physical contradiction modeling, and separation principles.
- Su-Field modeling and 76-item Standard Inventive Solutions index using the public MATRIZ five-class numbering.
- ARIZ-85C operational map, ideality/IFR/resources, FOS/effects, S-curve/TESE, concept substantiation, worked examples, deterministic matrix lookup, and TRIZ integrity validation.
- TRIZ source/provenance map and vendored MIT license notice.

### Changed

- Integrated TRIZ as opt-in and returned generated concepts to First-Principles/evidence/safety validation.
- Updated repository validator, GitHub Actions, README, notices, and citation metadata for TRIZ support.

## [1.0.0] — 2026-08-08

### Added

- Agent Skills-compatible `open-deep-mind/SKILL.md`.
- First Philosophy and First Principles engines.
- Foundation Charter and Φ8 foundation-qualification protocol.
- D/O/L/C/A/E/V/U proposition ledger and JSON schema.
- First-principles decomposition, model, falsification, and decision protocol.
- Cross-domain routing for science, engineering, modeling, strategy, policy, personal decisions, and creative/product innovation.
- More than thirty executable method cards.
- Red-blocker gate and twelve-dimension 100-point quality rubric.
- Scale-bridge and uncertainty audit.
- Failure-mode catalog, worked examples, output templates, validators, CI, bilingual README files, visual diagrams, licensing and maintenance documentation.
