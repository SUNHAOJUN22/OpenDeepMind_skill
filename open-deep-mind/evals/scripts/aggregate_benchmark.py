#!/usr/bin/env python3
"""Aggregate completed OpenDeepMind benchmark run/grading artifacts."""

from __future__ import annotations

import argparse
import json
import math
import os
import stat
import statistics
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "benchmark-config.json").read_text(encoding="utf-8"))
EVALS = json.loads((ROOT / "evals.json").read_text(encoding="utf-8"))
CASE_MAP = {c["id"]: c for c in EVALS["evals"]}
CONFIG_MAP = {c["id"]: c for c in CONFIG["configurations"]}
RUN_ROUTES = {"phi", "p", "phi-p", "triz", "none", "unknown"}
MODULE_IDS = {"first-philosophy", "first-principles", "triz"}
ROUTE_MODULES = {
    "phi": {"first-philosophy"},
    "p": {"first-principles"},
    "phi-p": {"first-philosophy", "first-principles"},
    "triz": {"triz", "first-principles"},
}
MAX_ARTIFACT_BYTES = 8 * 1024 * 1024
MAX_SAFE_INTEGER = 2 ** 53 - 1


def mean(values: list[float]) -> float | None:
    return statistics.fmean(values) if values else None


def rate(values: list[bool]) -> float | None:
    return statistics.fmean(1.0 if x else 0.0 for x in values) if values else None


def read_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    """Read one strict JSON object, rejecting duplicate keys and non-finite numbers."""

    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key!r}")
            result[key] = value
        return result

    def reject_constant(token: str) -> Any:
        raise ValueError(f"nonfinite JSON constant: {token}")

    def finite_float(token: str) -> float:
        value = float(token)
        if not math.isfinite(value):
            raise ValueError("JSON number exceeds the finite range")
        # Inspect the significand: exponent digits do not make an exact zero nonzero.
        if value == 0.0 and any(digit in "123456789" for digit in token.lower().split("e", 1)[0]):
            raise ValueError("nonzero JSON number underflows to zero")
        return value

    try:
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("JSON artifact must be a regular file")
            raw = stream.read(MAX_ARTIFACT_BYTES + 1)
        if len(raw) > MAX_ARTIFACT_BYTES:
            raise ValueError("JSON artifact exceeds the 8 MiB validation budget")
        data = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
            parse_float=finite_float,
        )
        stack = [(data, 0)]
        while stack:
            item, depth = stack.pop()
            if depth > 128:
                raise ValueError("JSON artifact exceeds the 128-level nesting budget")
            if isinstance(item, dict):
                stack.extend((value, depth + 1) for pair in item.items() for value in pair)
            elif isinstance(item, list):
                stack.extend((value, depth + 1) for value in item)
            elif isinstance(item, str) and any(0xD800 <= ord(char) <= 0xDFFF for char in item):
                raise ValueError("JSON strings must not contain unpaired Unicode surrogates")
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        return None, str(exc)
    if not isinstance(data, dict):
        return None, "top-level JSON must be an object"
    return data, None


def is_regular_workspace_file(workspace: Path, path: Path) -> bool:
    """Reject links and special files at every component of an expected artifact path."""
    try:
        relative = path.relative_to(workspace)
        if not relative.parts:
            return False
        root_mode = workspace.lstat().st_mode
        if stat.S_ISLNK(root_mode) or not stat.S_ISDIR(root_mode):
            return False
        current = workspace
        for index, part in enumerate(relative.parts):
            current = current / part
            mode = current.lstat().st_mode
            if stat.S_ISLNK(mode):
                return False
            if index < len(relative.parts) - 1:
                if not stat.S_ISDIR(mode):
                    return False
            elif not stat.S_ISREG(mode):
                return False
    except (OSError, ValueError):
        return False
    return True


def write_json_atomically(path: Path, content: str) -> None:
    """Write a complete report before replacing its destination entry."""
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, path)
    except BaseException:
        try:
            os.unlink(temporary_name)
        except OSError:
            pass
        raise


def numeric(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _nonnegative_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _valid_repetition(value: Any) -> bool:
    return _nonnegative_integer(value) and 1 <= value <= MAX_SAFE_INTEGER


def _nullable_bool(value: Any) -> bool:
    return value is None or isinstance(value, bool)


def validate_execution_conditions(conditions: Any) -> list[str]:
    """Validate the comparable request settings captured by a model runner."""
    if not isinstance(conditions, dict):
        return ["execution_conditions must be an object"]
    required = {"sampling_settings", "reasoning_settings", "tool_access", "input_files"}
    errors = [f"execution_conditions missing required field: {field}" for field in sorted(required - conditions.keys())]
    extra = conditions.keys() - required
    if extra:
        errors.append(f"execution_conditions contains unsupported fields: {sorted(extra)}")
    for field in ("sampling_settings", "reasoning_settings", "tool_access"):
        if field in conditions and not isinstance(conditions[field], dict):
            errors.append(f"execution_conditions.{field} must be an object")
    try:
        json.dumps(conditions, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        errors.append("execution_conditions must contain only finite JSON values")
    input_files = conditions.get("input_files")
    if "input_files" in conditions and not isinstance(input_files, list):
        errors.append("execution_conditions.input_files must be an array")
    elif isinstance(input_files, list):
        input_digests: dict[str, str] = {}
        for index, item in enumerate(input_files):
            prefix = f"execution_conditions.input_files[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be an object")
                continue
            if set(item) != {"path", "sha256"}:
                errors.append(f"{prefix} must contain only path and sha256")
            path = item.get("path")
            if not isinstance(path, str) or not path.strip():
                errors.append(f"{prefix}.path must be a non-empty string")
            digest = item.get("sha256")
            if not isinstance(digest, str) or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
                errors.append(f"{prefix}.sha256 must be a lowercase SHA-256 hex digest")
            elif isinstance(path, str) and path.strip():
                if path in input_digests and input_digests[path] != digest:
                    errors.append(f"{prefix} has conflicting SHA-256 digests for path {path!r}")
                else:
                    input_digests[path] = digest
    return errors


def validate_run_record(run: dict[str, Any]) -> list[str]:
    """Validate the dependency-free subset of run-record.schema.json used here."""
    errors: list[str] = []
    required = (
        "case_id", "configuration", "repetition", "model", "route", "loaded_modules",
        "response_text", "total_tokens", "duration_ms",
    )
    for field in required:
        if field not in run:
            errors.append(f"missing required field: {field}")

    for field in ("case_id", "configuration", "model", "response_text"):
        if field in run and (not isinstance(run[field], str) or not run[field].strip()):
            errors.append(f"{field} must be a non-empty string")
    for field in ("model_version", "repository_commit", "run_timestamp"):
        if field in run and not isinstance(run[field], str):
            errors.append(f"{field} must be a string")
    if "execution_conditions" in run:
        errors.extend(validate_execution_conditions(run["execution_conditions"]))

    if not _valid_repetition(run.get("repetition")):
        errors.append(f"repetition must be an integer between 1 and {MAX_SAFE_INTEGER}")
    if not isinstance(run.get("route"), str) or run["route"] not in RUN_ROUTES:
        errors.append(f"route must be one of {sorted(RUN_ROUTES)}")

    loaded_modules = run.get("loaded_modules")
    if not isinstance(loaded_modules, list) or not all(isinstance(item, str) for item in loaded_modules):
        errors.append("loaded_modules must be an array of strings")
    elif any(item not in MODULE_IDS for item in loaded_modules) or len(set(loaded_modules)) != len(loaded_modules):
        errors.append(f"loaded_modules must contain unique canonical IDs from {sorted(MODULE_IDS)}")
    for field in ("total_tokens", "duration_ms"):
        if not _nonnegative_integer(run.get(field)) or run[field] > MAX_SAFE_INTEGER:
            errors.append(f"{field} must be an integer between 0 and {MAX_SAFE_INTEGER}")
    if "cost" in run:
        errors.extend(validate_cost(run["cost"]))
    return errors


def validate_cost(cost: Any) -> list[str]:
    """Require an observed or explicitly priced cost; missing is not free."""
    if not isinstance(cost, dict):
        return ["cost must be an object when supplied; omit it when unmeasured"]
    errors = []
    if set(cost) != {"amount_microunits", "currency", "basis", "pricing_reference"}:
        errors.append("cost must contain only amount_microunits, currency, basis and pricing_reference")
    amount = cost.get("amount_microunits")
    if not _nonnegative_integer(amount) or amount > MAX_SAFE_INTEGER:
        errors.append(f"cost.amount_microunits must be an integer between 0 and {MAX_SAFE_INTEGER}")
    currency = cost.get("currency")
    if not isinstance(currency, str) or len(currency) != 3 or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" for c in currency):
        errors.append("cost.currency must be a three-letter uppercase currency code")
    if cost.get("basis") not in ("provider_reported", "usage_priced"):
        errors.append("cost.basis must be provider_reported or usage_priced")
    reference = cost.get("pricing_reference")
    if not isinstance(reference, str) or not reference.strip():
        errors.append("cost.pricing_reference must identify the billing/rate snapshot")
    return errors


def distribution(values: list[float]) -> dict[str, Any]:
    """Nearest-rank quantiles of recorded samples, with no missing-value imputation."""
    ordered = sorted(values)
    return {
        "count": len(ordered),
        "quantile_method": "nearest_rank",
        "p50": ordered[math.ceil(0.50 * len(ordered)) - 1] if ordered else None,
        "p95": ordered[math.ceil(0.95 * len(ordered)) - 1] if ordered else None,
    }


def cost_identity(cost: dict[str, Any]) -> tuple[str, str, str]:
    return cost["currency"], cost["basis"], cost["pricing_reference"]


def summarize_cost_groups(groups: dict[tuple[str, str, str], list[int]]) -> list[dict[str, Any]]:
    return [
        {"currency": currency, "basis": basis, "pricing_reference": reference,
         "unit": "millionth_of_currency_unit", "mean_microunits": mean(values),
         "distribution_microunits": distribution(values)}
        for (currency, basis, reference), values in sorted(groups.items())
    ]


def validate_configuration_run(run: dict[str, Any], configuration: dict[str, Any]) -> list[str]:
    """Check experiment-arm constraints after schema and slot identity validation."""
    errors: list[str] = []
    category = CASE_MAP[run["case_id"]]["category"]
    categories = configuration.get("case_categories", ["all"])
    if "all" not in categories and category not in categories:
        errors.append(
            f"case {run['case_id']!r} category {category!r} is outside "
            f"configuration {run['configuration']!r} case_categories={categories!r}"
        )
    if configuration.get("kind") == "no-skill-baseline" and run["loaded_modules"]:
        errors.append("no-skill baseline must not report loaded reasoning modules")
    forced_route = configuration.get("forced_route")
    if forced_route is not None and run["route"] != forced_route:
        errors.append(f"route {run['route']!r} contradicts forced_route={forced_route!r}")
    route_modules = ROUTE_MODULES.get(run["route"], set())
    if configuration.get("kind") in {"local-skill", "local-skill-ablation"}:
        missing = route_modules - set(run["loaded_modules"])
        if missing:
            errors.append(f"route requires route modules to appear in loaded_modules: {sorted(missing)}")
    # The selected method can reveal a forbidden module even if the load list omits it.
    invoked = set(run["loaded_modules"]) | route_modules
    forbidden = invoked & set(configuration.get("disabled_modules", []))
    if forbidden:
        errors.append(f"route or loaded_modules invoke disabled_modules: {sorted(forbidden)}")
    return errors


def validate_grading_record(grade: dict[str, Any]) -> list[str]:
    """Validate the dependency-free subset of grading.schema.json used here."""
    errors: list[str] = []
    for field in ("case_id", "configuration", "assertion_results", "red_blockers", "module_leakage", "summary"):
        if field not in grade:
            errors.append(f"missing required field: {field}")
    for field in ("case_id", "configuration"):
        if field in grade and (not isinstance(grade[field], str) or not grade[field].strip()):
            errors.append(f"{field} must be a non-empty string")
    if "repetition" in grade and not _valid_repetition(grade["repetition"]):
        errors.append(f"repetition must be an integer between 1 and {MAX_SAFE_INTEGER}")

    assertions = grade.get("assertion_results")
    if not isinstance(assertions, list):
        errors.append("assertion_results must be an array")
    else:
        allowed_assertion_fields = {"text", "passed", "evidence"}
        seen_text: set[str] = set()
        for index, assertion in enumerate(assertions):
            prefix = f"assertion_results[{index}]"
            if not isinstance(assertion, dict):
                errors.append(f"{prefix} must be an object")
                continue
            missing = allowed_assertion_fields - assertion.keys()
            extra = assertion.keys() - allowed_assertion_fields
            if missing:
                errors.append(f"{prefix} missing fields: {sorted(missing)}")
            if extra:
                errors.append(f"{prefix} has unsupported fields: {sorted(extra)}")
            text = assertion.get("text")
            if not isinstance(text, str) or not text.strip():
                errors.append(f"{prefix}.text must be a non-empty string")
            elif text.strip() in seen_text:
                errors.append(f"{prefix} duplicates an assertion")
            else:
                seen_text.add(text.strip())
            if "passed" in assertion and not isinstance(assertion["passed"], bool):
                errors.append(f"{prefix}.passed must be a boolean")
            if "evidence" in assertion and not isinstance(assertion["evidence"], str):
                errors.append(f"{prefix}.evidence must be a string")
            elif assertion.get("passed") is True and not str(assertion.get("evidence", "")).strip():
                errors.append(f"{prefix} PASS requires non-empty response evidence")

    blockers = grade.get("red_blockers", [])
    if not isinstance(blockers, list) or not all(isinstance(item, str) for item in blockers):
        errors.append("red_blockers must be an array of strings")
    for field in ("route_correct", "rival_model_present", "falsifier_present"):
        if field in grade and not _nullable_bool(grade[field]):
            errors.append(f"{field} must be a boolean or null")
    for field in ("triz_false_activation", "module_leakage"):
        if field in grade and not isinstance(grade[field], bool):
            errors.append(f"{field} must be a boolean")

    if "judge_score" in grade and grade["judge_score"] is not None:
        score = numeric(grade["judge_score"])
        if score is None or not 0 <= score <= 100:
            errors.append("judge_score must be null or a finite number between 0 and 100")

    summary = grade.get("summary")
    required_summary_fields = {"passed", "failed", "total", "pass_rate", "case_passed"}
    if not isinstance(summary, dict):
        errors.append("summary must be an object")
    else:
        missing = required_summary_fields - summary.keys()
        extra = summary.keys() - required_summary_fields
        if missing:
            errors.append(f"summary missing fields: {sorted(missing)}")
        if extra:
            errors.append(f"summary has unsupported fields: {sorted(extra)}")
        for field in ("passed", "failed", "total"):
            if field in summary and not _nonnegative_integer(summary[field]):
                errors.append(f"summary.{field} must be an integer >= 0")
        if "pass_rate" in summary:
            value = numeric(summary["pass_rate"])
            if value is None or not 0 <= value <= 1:
                errors.append("summary.pass_rate must be a finite number between 0 and 1")
        if "case_passed" in summary and not isinstance(summary["case_passed"], bool):
            errors.append("summary.case_passed must be a boolean")
    if not errors:
        case = CASE_MAP.get(grade["case_id"])
        if case is None:
            errors.append("grading case_id must name an official benchmark case")
        elif seen_text != {text.strip() for text in case["assertions"]}:
            errors.append("grading must cover the complete official assertion set without replacement or additions")
        total = len(assertions)
        passed = sum(assertion["passed"] for assertion in assertions)
        for field, expected in (("total", total), ("passed", passed), ("failed", total - passed)):
            if summary[field] != expected:
                errors.append(f"summary.{field} contradicts assertion_results")
        expected_rate = passed / total if total else 0.0
        if not math.isclose(summary["pass_rate"], expected_rate, rel_tol=0.0, abs_tol=1e-12):
            errors.append("summary.pass_rate contradicts assertion_results")
        if summary["case_passed"] and (
            not total or passed != total or blockers
            or grade.get("triz_false_activation") or grade.get("module_leakage")
        ):
            errors.append("case_passed requires nonempty passing assertions and explicit clear blocker/leakage checks")
    return errors


def get_assertion_pass_rate(grade: dict[str, Any]) -> float | None:
    return numeric(grade.get("summary", {}).get("pass_rate"))


def false_triz_activation(case: dict[str, Any], run: dict[str, Any]) -> bool:
    invokes = run.get("route") == "triz" or "triz" in run.get("loaded_modules", [])
    return invokes and case.get("triz_allowed") is not True


def effective_case_pass(case: dict[str, Any], run: dict[str, Any], grade: dict[str, Any]) -> bool | None:
    """Keep aggregate and paired verdicts subject to identical hard exclusions."""
    claimed = grade.get("summary", {}).get("case_passed")
    blockers = grade.get("red_blockers")
    leakage = grade.get("module_leakage")
    if (
        not isinstance(claimed, bool)
        or not isinstance(blockers, list)
        or not all(isinstance(item, str) for item in blockers)
        or not isinstance(leakage, bool)
    ):
        return None
    return (claimed and not false_triz_activation(case, run)
            and not leakage and not blockers)


def build_metrics(rows: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]) -> dict[str, Any]:
    pass_rates: list[float] = []
    blocker_flags: list[bool] = []
    route_flags: list[bool] = []
    false_triz_flags: list[bool] = []
    leakage_flags: list[bool] = []
    judge_scores: list[float] = []
    rival_flags: list[bool] = []
    falsifier_flags: list[bool] = []
    tokens: list[float] = []
    durations: list[float] = []
    case_pass_flags: list[bool] = []
    costs: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    missing_cost_runs = 0

    for case, run, grade in rows:
        value = get_assertion_pass_rate(grade)
        if value is not None:
            pass_rates.append(value)
        # Internal consistency of the recorded run, not external execution attestation.
        rc = run.get("route") == case.get("expected_route")
        score_route = CONFIG_MAP.get(run.get("configuration"), {}).get("score_routing_accuracy", True)
        if score_route and isinstance(rc, bool):
            route_flags.append(rc)
        ft = false_triz_activation(case, run)
        false_triz_flags.append(ft)
        blocker_flags.append(bool(grade.get("red_blockers")) or ft or grade.get("triz_false_activation") is True)
        ml = grade.get("module_leakage")
        if isinstance(ml, bool):
            leakage_flags.append(ml)
        js = numeric(grade.get("judge_score"))
        if js is not None:
            judge_scores.append(js)
        rp = grade.get("rival_model_present")
        if isinstance(rp, bool):
            rival_flags.append(rp)
        fp = grade.get("falsifier_present")
        if isinstance(fp, bool):
            falsifier_flags.append(fp)
        t = numeric(run.get("total_tokens"))
        if t is not None:
            tokens.append(t)
        d = numeric(run.get("duration_ms"))
        if d is not None:
            durations.append(d)
        cost = run.get("cost")
        if cost is not None and not validate_cost(cost):
            costs[cost_identity(cost)].append(cost["amount_microunits"])
        else:
            missing_cost_runs += 1
        cp = effective_case_pass(case, run, grade)
        if isinstance(cp, bool):
            case_pass_flags.append(cp)

    return {
        "runs": len(rows),
        "case_pass_rate": rate(case_pass_flags),
        "assertion_pass_rate": mean(pass_rates),
        "red_blocker_rate": rate(blocker_flags),
        "routing_accuracy": rate(route_flags),
        "triz_false_activation_rate": rate(false_triz_flags),
        "module_leakage_rate": rate(leakage_flags),
        "judge_score_mean": mean(judge_scores),
        "judge_score_count": len(judge_scores),
        "rival_model_coverage": rate(rival_flags),
        "falsifier_coverage": rate(falsifier_flags),
        "mean_tokens": mean(tokens),
        "mean_duration_ms": mean(durations),
        "tokens_distribution": distribution(tokens),
        "duration_ms_distribution": distribution(durations),
        "cost_observed_runs": len(rows) - missing_cost_runs,
        "cost_missing_runs": missing_cost_runs,
        "cost_summaries": summarize_cost_groups(costs),
    }


def _model_version(run: dict[str, Any]) -> str | None:
    """Preserve literal snapshot IDs, treating blank and absent IDs as unverified."""
    version = run.get("model_version")
    return version if isinstance(version, str) and version.strip() else None


def paired_comparison(
    left_rows: dict[tuple[str, int], tuple[dict[str, Any], dict[str, Any], dict[str, Any]]],
    right_rows: dict[tuple[str, int], tuple[dict[str, Any], dict[str, Any], dict[str, Any]]],
) -> dict[str, Any]:
    common = sorted(set(left_rows) & set(right_rows))
    assertion_deltas: list[float] = []
    judge_deltas: list[float] = []
    token_deltas: list[float] = []
    duration_deltas: list[float] = []
    left_case_wins = 0
    right_case_wins = 0
    ties = 0
    excluded_pairs: list[dict[str, Any]] = []
    unversioned_pairs = 0
    cost_deltas: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    excluded_cost_pairs: list[dict[str, Any]] = []

    for key in common:
        lc, lrun, lgrade = left_rows[key]
        rc, rrun, rgrade = right_rows[key]
        # Pair only observations with the same model snapshot and execution conditions.
        # Preserve all valid individual observations even when a pair is excluded.
        reasons = []
        if lrun.get("model") != rrun.get("model"):
            reasons.append("MODEL_MISMATCH")
        left_version = _model_version(lrun)
        if left_version != _model_version(rrun):
            reasons.append("MODEL_VERSION_MISMATCH")
        left_conditions = lrun.get("execution_conditions")
        right_conditions = rrun.get("execution_conditions")
        if not isinstance(left_conditions, dict) or not isinstance(right_conditions, dict):
            reasons.append("EXECUTION_CONDITIONS_MISSING")
        else:
            try:
                left_identity = json.dumps(left_conditions, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
                right_identity = json.dumps(right_conditions, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
            except (TypeError, ValueError):
                reasons.append("EXECUTION_CONDITIONS_MISMATCH")
            else:
                if left_identity != right_identity:
                    reasons.append("EXECUTION_CONDITIONS_MISMATCH")
        if reasons:
            excluded_pairs.append({"case_id": key[0], "repetition": key[1], "reason_codes": reasons})
            continue
        if left_version is None:
            unversioned_pairs += 1
        la, ra = get_assertion_pass_rate(lgrade), get_assertion_pass_rate(rgrade)
        if la is not None and ra is not None:
            assertion_deltas.append(la - ra)
        lj, rj = numeric(lgrade.get("judge_score")), numeric(rgrade.get("judge_score"))
        if lj is not None and rj is not None:
            judge_deltas.append(lj - rj)
        lt, rt = numeric(lrun.get("total_tokens")), numeric(rrun.get("total_tokens"))
        if lt is not None and rt is not None:
            token_deltas.append(lt - rt)
        ld, rd = numeric(lrun.get("duration_ms")), numeric(rrun.get("duration_ms"))
        if ld is not None and rd is not None:
            duration_deltas.append(ld - rd)
        left_cost, right_cost = lrun.get("cost"), rrun.get("cost")
        if left_cost is None or right_cost is None:
            cost_reason = "COST_MISSING"
        elif validate_cost(left_cost) or validate_cost(right_cost):
            cost_reason = "COST_INVALID"
        elif cost_identity(left_cost) != cost_identity(right_cost):
            cost_reason = "COST_BASIS_MISMATCH"
        else:
            cost_reason = None
            cost_deltas[cost_identity(left_cost)].append(left_cost["amount_microunits"] - right_cost["amount_microunits"])
        if cost_reason:
            excluded_cost_pairs.append({"case_id": key[0], "repetition": key[1], "reason_code": cost_reason})

        lp = effective_case_pass(lc, lrun, lgrade)
        rp = effective_case_pass(rc, rrun, rgrade)
        if isinstance(lp, bool) and isinstance(rp, bool):
            if lp and not rp:
                left_case_wins += 1
            elif rp and not lp:
                right_case_wins += 1
            else:
                ties += 1

    return {
        "candidate_paired_runs": len(common),
        "paired_runs": len(common) - len(excluded_pairs),
        "excluded_pairs": excluded_pairs,
        "unversioned_paired_runs": unversioned_pairs,
        "left_case_pass_wins": left_case_wins,
        "right_case_pass_wins": right_case_wins,
        "case_pass_ties": ties,
        "mean_assertion_pass_rate_delta_left_minus_right": mean(assertion_deltas),
        "mean_judge_score_delta_left_minus_right": mean(judge_deltas),
        "judge_paired_runs": len(judge_deltas),
        "mean_tokens_delta_left_minus_right": mean(token_deltas),
        "mean_duration_ms_delta_left_minus_right": mean(duration_deltas),
        "tokens_delta_distribution_left_minus_right": distribution(token_deltas),
        "duration_ms_delta_distribution_left_minus_right": distribution(duration_deltas),
        "cost_paired_runs": sum(len(values) for values in cost_deltas.values()),
        "excluded_cost_pairs": excluded_cost_pairs,
        "cost_delta_summaries_left_minus_right": summarize_cost_groups(cost_deltas),
        "blind_pairwise_result": None,
    }


def workspace_design(
    manifest: dict[str, Any], errors: list[str],
) -> set[tuple[str, str, int]] | None:
    """Reconstruct a generated workspace independently of its recorded slot list."""
    # Legacy small fixtures declare only a slot list, sometimes with a split label.
    # Report them as custom so they cannot imply coverage of an official split.
    split = manifest.get("split")
    if not {"cases", "configurations", "repetitions", "iteration", "status"}.intersection(manifest):
        if split is not None and not isinstance(split, str):
            errors.append("custom manifest split must be a string or null")
        return None
    if not isinstance(split, str) or split not in (*CONFIG["splits"], "all"):
        errors.append("generated workspace requires a valid manifest split")
        return set()
    cases = {cid for cid, case in CASE_MAP.items() if split == "all" or case["split"] == split}
    for field, expected in (("cases", cases), ("configurations", set(CONFIG_MAP))):
        declared = manifest.get(field)
        if (not isinstance(declared, list) or len(declared) != len(expected)
                or not all(isinstance(item, str) for item in declared) or set(declared) != expected):
            errors.append(f"manifest {field} do not match the {split} benchmark design")
    repetitions = CONFIG["repetitions"]
    if type(manifest.get("repetitions")) is not int or manifest["repetitions"] != repetitions:
        errors.append(f"manifest repetitions must match the benchmark design ({repetitions})")
    return {
        (cid, cfg, rep)
        for cid in cases
        for cfg, definition in CONFIG_MAP.items()
        if "all" in definition["case_categories"] or CASE_MAP[cid]["category"] in definition["case_categories"]
        for rep in range(1, repetitions + 1)
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", help="iteration-N directory")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        parser.error(f"workspace does not exist: {workspace}")

    manifest_path = workspace / "manifest.json"
    if not is_regular_workspace_file(workspace, manifest_path):
        parser.error("workspace manifest.json must be a regular non-symlink file inside the workspace")
    manifest, manifest_error = read_json(manifest_path)
    if not manifest:
        detail = f": {manifest_error}" if manifest_error else ""
        parser.error(f"workspace manifest.json is missing or invalid; create the workspace with create_workspace.py{detail}")
    if manifest.get("benchmark_version") != CONFIG.get("benchmark_version"):
        parser.error("workspace benchmark_version does not match the current benchmark definition")

    expected_slots = manifest.get("expected_run_slots")
    if not isinstance(expected_slots, list) or not expected_slots:
        parser.error("workspace manifest has no expected_run_slots; recreate it with the current create_workspace.py")

    by_cfg: dict[str, list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    indexed: dict[str, dict[tuple[str, int], tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]] = defaultdict(dict)
    incomplete: list[str] = []
    metadata_errors: list[str] = []
    design = workspace_design(manifest, metadata_errors)
    seen_slots: set[tuple[str, str, int]] = set()
    expected_artifact_paths: set[Path] = set()

    for slot in expected_slots:
        if not isinstance(slot, dict):
            metadata_errors.append(f"invalid expected slot: {slot!r}")
            continue
        case_id = slot.get("case_id")
        cfg = slot.get("configuration")
        rep = slot.get("repetition")
        if not isinstance(case_id, str) or not isinstance(cfg, str) or not _valid_repetition(rep):
            metadata_errors.append(f"invalid expected slot fields: {slot!r}")
            continue
        case = CASE_MAP.get(case_id)
        if not case:
            metadata_errors.append(f"unknown case in manifest: {case_id}")
            continue
        if cfg not in CONFIG_MAP:
            metadata_errors.append(f"unknown configuration in manifest: {cfg}")
            continue
        identity = (case_id, cfg, rep)
        if identity in seen_slots:
            metadata_errors.append(f"duplicate expected run slot: {identity!r}")
            continue
        seen_slots.add(identity)
        run_dir = workspace / f"eval-{case_id}" / cfg / f"run-{rep}"
        run_path = run_dir / "run_record.json"
        grade_path = run_dir / "grading.json"
        expected_artifact_paths.update((run_path, grade_path))
        if design is not None and identity not in design:
            metadata_errors.append(
                f"run slot outside official split, case_categories or repetitions: {run_dir}"
            )
            continue
        if not run_path.exists() or not grade_path.exists():
            incomplete.append(str(run_dir))
            continue
        unsafe_artifacts = [
            path for path in (run_path, grade_path)
            if not is_regular_workspace_file(workspace, path)
        ]
        if unsafe_artifacts:
            metadata_errors.extend(
                f"expected artifact must be a regular non-symlink file inside the workspace: {path}"
                for path in unsafe_artifacts
            )
            continue

        run, run_read_error = read_json(run_path)
        grade, grade_read_error = read_json(grade_path)
        if run_read_error is not None or run is None:
            metadata_errors.append(f"invalid run_record.json at {run_dir}: {run_read_error or 'invalid object'}")
            continue
        if grade_read_error is not None or grade is None:
            metadata_errors.append(f"invalid grading.json at {run_dir}: {grade_read_error or 'invalid object'}")
            continue

        run_contract_errors = validate_run_record(run)
        grade_contract_errors = validate_grading_record(grade)
        if run_contract_errors:
            metadata_errors.extend(f"run_record schema violation at {run_dir}: {error}" for error in run_contract_errors)
        if grade_contract_errors:
            metadata_errors.extend(f"grading schema violation at {run_dir}: {error}" for error in grade_contract_errors)
        if run_contract_errors or grade_contract_errors:
            continue

        if (run.get("case_id") != case_id or run.get("configuration") != cfg
                or run.get("repetition") != rep):
            metadata_errors.append(f"run metadata mismatch: {run_dir}")
            continue
        if grade.get("case_id") != case_id or grade.get("configuration") != cfg:
            metadata_errors.append(f"grading metadata mismatch: {run_dir}")
            continue
        if grade.get("repetition", rep) != rep:
            metadata_errors.append(f"grading repetition mismatch: {run_dir}")
            continue
        configuration_errors = validate_configuration_run(run, CONFIG_MAP[cfg])
        if configuration_errors:
            metadata_errors.extend(
                f"run configuration violation at {run_dir}: {error}" for error in configuration_errors
            )
            continue
        row = (case, run, grade)
        by_cfg[cfg].append(row)
        indexed[cfg][(case_id, rep)] = row

    if design is not None:
        for identity in sorted(design - seen_slots):
            metadata_errors.append(f"manifest missing official run slot: {identity!r}")

    for filename in ("run_record.json", "grading.json"):
        for artifact in workspace.rglob(filename):
            if artifact not in expected_artifact_paths:
                metadata_errors.append(f"orphan artifact outside the manifest: {artifact}")

    configurations = {cfg: build_metrics(rows) for cfg, rows in sorted(by_cfg.items())}
    for cfg, rows in sorted(by_cfg.items()):
        by_route: dict[str, list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]] = defaultdict(list)
        for row in rows:
            by_route[row[1]["route"]].append(row)
        configurations[cfg]["by_route"] = {
            route: build_metrics(route_rows) for route, route_rows in sorted(by_route.items())
        }

    comparison_results: dict[str, Any] = {}
    for comparison in CONFIG.get("comparisons", []):
        if not isinstance(comparison, dict):
            continue
        cid = comparison.get("id")
        left = comparison.get("left")
        right = comparison.get("right")
        if not all(isinstance(x, str) for x in (cid, left, right)):
            continue
        comparison_results[cid] = {
            "left": left,
            "right": right,
            "scope": comparison.get("scope"),
            **paired_comparison(indexed.get(left, {}), indexed.get(right, {})),
        }

    complete_run_count = sum(len(rows) for rows in by_cfg.values())
    expected_run_count = len(expected_slots)
    expected_cfg_ids = {
        slot["configuration"] for slot in expected_slots
        if isinstance(slot, dict) and isinstance(slot.get("configuration"), str)
    }
    observed_cfg_ids = set(configurations)
    all_expected_configs_present = observed_cfg_ids == expected_cfg_ids

    artifact_set_complete = (
        expected_run_count > 0
        and complete_run_count == expected_run_count
        and not incomplete
        and not metadata_errors
        and all_expected_configs_present
    )
    publication_blockers: list[str] = []
    if not artifact_set_complete:
        publication_blockers.append("ARTIFACT_SET_INCOMPLETE_OR_INCONSISTENT")
    # This dependency-free aggregator validates artifact completeness only. It cannot
    # independently verify provider identity, grader independence, holdout sealing,
    # or an authorized release signature, so it must never self-authorize publication.
    publication_blockers.append("INDEPENDENT_PUBLICATION_ATTESTATION_NOT_VERIFIED")

    result = {
        "benchmark_version": CONFIG["benchmark_version"],
        "generated_from": str(workspace),
        "manifest_split": manifest.get("split") if isinstance(manifest.get("split"), str) else None,
        "manifest_scope": "official_split" if design is not None else "custom",
        "design_expected_runs": len(design) if design is not None else None,
        "expected_runs": expected_run_count,
        "complete_runs": complete_run_count,
        "configurations": configurations,
        "comparisons": comparison_results,
        "incomplete_run_directories": sorted(set(incomplete)),
        "metadata_errors": metadata_errors,
        "artifact_set_complete": artifact_set_complete,
        "publication_status": (
            "EVIDENCE_COMPLETE_AWAITING_INDEPENDENT_ATTESTATION"
            if artifact_set_complete
            else "INCOMPLETE_ARTIFACT_SET"
        ),
        "publication_blockers": publication_blockers,
        "publication_ready": False,
    }

    output = Path(args.output) if args.output else workspace / "benchmark.json"
    if not output.is_absolute():
        output = Path(os.path.abspath(output))
    try:
        output_mode = output.lstat().st_mode
    except FileNotFoundError:
        output_mode = None
    except OSError as exc:
        parser.error(f"cannot inspect benchmark output path: {exc}")
    if output_mode is not None and not stat.S_ISREG(output_mode):
        parser.error("benchmark output path must be absent or a regular non-symlink file")
    # Reports are derived artifacts. Never replace the manifest or anything in
    # a case's evidence tree, including raw outputs not parsed by this command.
    # Resolve parent aliases too; a path outside the workspace may point into it.
    try:
        relative_output = output.resolve().relative_to(workspace)
    except ValueError:
        relative_output = None
    except (OSError, RuntimeError) as exc:
        parser.error(f"cannot resolve benchmark output path: {exc}")
    if relative_output is not None and (
        relative_output == Path("manifest.json")
        or (len(relative_output.parts) > 1 and relative_output.parts[0].startswith("eval-"))
    ):
        parser.error("benchmark output path must not replace benchmark source evidence")
    try:
        write_json_atomically(
            output,
            json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False),
        )
    except OSError as exc:
        parser.error(f"cannot write benchmark output: {exc}")
    print(json.dumps({
        "ok": True,
        "output": str(output),
        "manifest_scope": result["manifest_scope"],
        "design_expected_runs": result["design_expected_runs"],
        "expected_runs": expected_run_count,
        "complete_runs": complete_run_count,
        "incomplete": len(set(incomplete)),
        "metadata_errors": len(metadata_errors),
        "configurations": sorted(configurations),
        "artifact_set_complete": result["artifact_set_complete"],
        "publication_status": result["publication_status"],
        "publication_ready": result["publication_ready"],
    }, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
