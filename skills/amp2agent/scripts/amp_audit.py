"""Compare paper claims, native runs, MCP calls and independent replications."""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from evidence import (
    CONTEXT,
    SPEC,
    canonical,
    check_spec,
    checked_receipt,
    digest,
    load,
    local,
    number,
    obj,
    require,
    text,
)

DIMENSIONS = (
    "evaluation",
    "representation",
    "model",
    "training",
    "task",
    "constraints",
)
COMPARATORS = ("gpt", "claude", "manual")


def dec(value):
    return Decimal(str(number(value)))


def bounds(claim):
    center = dec(claim["value"])
    if "interval" in claim:
        require("tolerance" not in claim, "choose one uncertainty source")
        text(claim.get("interval_source"), "interval_source")
        pair = claim["interval"]
        require(isinstance(pair, list) and len(pair) == 2, "expected [lower, upper]")
        lo, hi = map(dec, pair)
        require(lo <= center <= hi, "paper value outside its interval")
        return lo, hi
    if "tolerance" in claim:
        rule = obj(claim["tolerance"], "independent calibration")
        text(rule.get("source"), "independent repeats source")
        text(rule.get("method"), "predeclared tolerance method")
        repeats = rule.get("repeats")
        require(
            isinstance(repeats, list) and len(repeats) >= 2, "need independent repeats"
        )
        for x in repeats:
            number(x)
        eps = dec(rule["absolute"])
        require(eps >= 0, "negative absolute tolerance")
        return center - eps, center + eps
    return None


def validate_plan(plan):
    require(
        set(plan)
        == {"paper", "max_rounds", "primary", "metrics", "conditions", "external"},
        "invalid plan fields",
    )
    text(plan.get("paper"), "paper")
    require(
        type(plan["max_rounds"]) is int and plan["max_rounds"] >= 0, "bad max_rounds"
    )
    claims = obj(plan["metrics"], "metrics")
    require(plan["primary"] in claims, "missing primary metric")
    for name, claim in claims.items():
        text(name, "metric id")
        obj(claim, name)
        require(
            claim.keys()
            <= {
                *CONTEXT,
                "value",
                "wrapper_atol",
                "evidence",
                "interval",
                "interval_source",
                "tolerance",
            },
            "unknown metric field",
        )
        require(
            ("interval" in claim) == ("interval_source" in claim),
            "interval and interval_source must be paired",
        )
        for k in (*CONTEXT, "evidence"):
            text(claim.get(k), k)
        require(dec(claim["wrapper_atol"]) >= 0, "bad wrapper tolerance")
        bounds(claim)
    conditions = obj(plan["conditions"], "conditions")
    require(set(conditions) == set(DIMENSIONS), "need five dimensions plus evaluation")
    for key, row in conditions.items():
        obj(row, key)
        require(
            set(row) == {"expected", "paper"}, "each condition needs expected and paper"
        )
        if row["expected"] is not None:
            text(row["expected"], "expected")
        text(row.get("paper"), "paper locator or search record")
    for key, check in obj(plan["external"], "external").items():
        require(key in claims, "undeclared external metric")
        check_spec(obj(check, key)["tool"])
        require(check["mode"] in ("external", "replay"), "invalid MCP mode")
        text(check.get("paper"), "external tool source")
    return digest(canonical(plan).encode())


def compare(claim, result):
    if result is None:
        return {"status": "missing"}
    obj(result, "observation")
    text(result.get("evidence"), "execution evidence")
    actual = dec(result["value"])
    differences = [k for k in CONTEXT if text(result.get(k), k) != claim[k]]
    if differences:
        return {"status": "incomparable", "fields": differences, "observed": result}
    limits = bounds(claim)
    status = "unbounded"
    if limits:
        status = "within" if limits[0] <= actual <= limits[1] else "outside"
    return {
        "status": status,
        "delta": float(actual - dec(claim["value"])),
        "observed": result,
    }


def review_round(plan, run, root):
    require(
        run.keys()
        <= {
            "run_id",
            "conditions",
            "native",
            "mcp",
            "external",
            "change",
            "stop_reason",
        },
        "unknown round field",
    )
    run_id = text(run.get("run_id"), "run_id")
    claims = plan["metrics"]
    for k, allowed in (
        ("native", claims),
        ("mcp", claims),
        ("external", plan["external"]),
        ("conditions", plan["conditions"]),
    ):
        require(obj(run.get(k, {}), k).keys() <= allowed.keys(), f"undeclared {k} key")
    conflicts, unknown = [], []
    evidence = {}
    for key in DIMENSIONS:
        expected = plan["conditions"][key]
        observed = obj(run.get("conditions", {}).get(key, {}), key)
        evidence[key] = {"claim": expected, "observation": observed}
        if not all(
            isinstance(s, str) and s.strip()
            for s in (
                expected.get("expected"),
                observed.get("actual"),
                observed.get("code"),
                observed.get("execution"),
            )
        ):
            unknown.append(key)
        elif observed["actual"] != expected["expected"]:
            conflicts.append(key)

    rows = {}
    receipts = {}
    for key, claim in claims.items():
        row = {k: compare(claim, run.get(k, {}).get(key)) for k in ("native", "mcp")}
        rows[key] = row
        if key in plan["external"]:
            spec = plan["external"][key]
            filename = run.get("external", {}).get(key)
            if filename is None:
                row["external"] = compare(claim, None)
            else:
                receipt = checked_receipt(root, filename, run_id, key)
                receipts[key] = receipt
                data = receipt["response"]
                for field in SPEC:
                    if canonical(spec["tool"][field]) != canonical(data["tool"][field]):
                        conflicts.append(f"{key}.tool.{field}")
                if receipt["mode"] != spec["mode"]:
                    unknown.append(f"{key}.tool.mode")
                row["external"] = compare(
                    claim, dict(data["result"], evidence=filename)
                )

        for channel, result in row.items():
            status = result["status"]
            tag = f"{key}.{channel}"
            if status == "missing" or (
                status == "unbounded" and key == plan["primary"]
            ):
                unknown.append(tag)
            elif status == "incomparable":
                conflicts.append(f"{tag}.context")
            elif status == "outside":
                conflicts.append(f"{tag}.paper")
        # Wrapper equivalence is an independent check, even when both miss the paper.
        for channel, ref in (("mcp", "native"), ("external", "mcp")):
            if channel not in row or not all(
                "observed" in row[k] for k in (ref, channel)
            ):
                continue
            left, right = row[channel]["observed"], row[ref]["observed"]
            if all(left[k] == right[k] for k in CONTEXT):
                delta = dec(left["value"]) - dec(right["value"])
                row[f"{channel}_minus_{ref}"] = float(delta)
                if abs(delta) > dec(claim["wrapper_atol"]):
                    conflicts.append(f"{key}.{channel}_vs_{ref}")
    return {
        "run_id": run_id,
        "conditions": evidence,
        "metrics": rows,
        "receipts": receipts,
        "conflicts": conflicts,
        "unknown": unknown,
    }


def validate_change(run, previous, root):
    change = obj(run["change"], "change")
    require(
        set(change) == {"dimension", "basis", "reference", "reason", "patch", "sha256"},
        "one documented change per round",
    )
    dimension = change["dimension"]
    require(dimension in DIMENSIONS, "invalid change dimension")
    if change["basis"] == "paper":
        require(
            previous["conditions"][dimension]["claim"]["expected"] is not None,
            "unreported condition must remain exploratory",
        )
    require(change["basis"] in ("paper", "exploratory"), "unknown correction basis")
    text(change["reference"], "correction reference")
    text(change["reason"], "correction reason")
    patch = local(root, change["patch"]).read_bytes()
    require(
        patch.strip() and digest(patch) == change["sha256"], "empty or changed patch"
    )
    for key in DIMENSIONS:
        before = previous["conditions"][key]["observation"].get("actual")
        after = run.get("conditions", {}).get(key, {}).get("actual")
        require(key == dimension or before == after, f"multiple changes: {key}")
    return change


def audit(plan, history, root):
    require(
        history.keys() <= {"plan_sha256", "comparators", "rounds"},
        "unknown history field",
    )
    fingerprint = validate_plan(plan)
    require(history["plan_sha256"] == fingerprint, "plan changed, start a new audit")
    comparators = obj(history.get("comparators", {}), "comparators")
    require(comparators.keys() <= set(COMPARATORS), "unexpected comparator")
    matrix = {}
    for channel in COMPARATORS:
        values = obj(comparators.get(channel, {}), channel)
        require(values.keys() <= plan["metrics"].keys(), "undeclared comparator metric")
        matrix[channel] = {
            k: compare(claim, values.get(k)) for k, claim in plan["metrics"].items()
        }
    runs = history["rounds"]
    require(isinstance(runs, list) and runs, "need a baseline run")
    seen, reports = set(), []
    exploratory = False
    for i, run in enumerate(runs):
        report = review_round(plan, obj(run, "run"), root)
        require(report["run_id"] not in seen, "duplicate run_id")
        seen.add(report["run_id"])
        if i == 0:
            require("change" not in run, "baseline cannot contain a correction")
        else:
            require(reports[-1]["decision"] == "correct", "correction after stop")
            change = validate_change(run, reports[-1], root)
            exploratory |= change["basis"] == "exploratory"
            report["change"] = change
        if i:
            for key, row in report["metrics"].items():
                previous = reports[-1]["metrics"][key]["mcp"]
                current = row["mcp"]
                if "delta" in previous and "delta" in current:
                    row["absolute_error_change"] = float(
                        abs(dec(current["delta"])) - abs(dec(previous["delta"]))
                    )
        if "stop_reason" in run:
            require(
                report["conflicts"] or report["unknown"], "cannot stop a passing round"
            )
            report["stop_reason"] = text(run["stop_reason"], "stop reason")
            decision = "stopped"
        elif report["conflicts"]:
            decision = "correct" if i < plan["max_rounds"] else "exhausted"
        elif report["unknown"]:
            decision = "pending"
        else:
            decision = "exploratory" if exploratory else "within"
        report.update(decision=decision, exploratory=exploratory)
        reports.append(report)
    return {
        "plan_sha256": fingerprint,
        "plan": plan,
        "comparators": matrix,
        "rounds": reports,
        "decision": reports[-1]["decision"],
    }


def markdown(report):
    plan = report["plan"]
    lines = [
        "# Amp2Agent",
        "",
        f"**{plan['paper']}** · {report['decision']}",
        "",
        f"主指标 `{plan['primary']}`，Δ = 观察值 − 论文原值。缺失或口径不同不计算 Δ。",
        "",
    ]

    for key, claim in plan["metrics"].items():
        limits = bounds(claim)
        band = f"[{limits[0]}, {limits[1]}]" if limits else "未确定"
        lines.append(
            f"- {key} · {claim['evidence']} · {claim['population']} · {claim['statistic']} · 验收范围 {band}"
        )
    lines.append("")

    def cell(result):
        if not result or "observed" not in result:
            return "—"
        delta = f" ({result['delta']:+.8g})" if "delta" in result else ""
        return f"{result['observed']['value']}{delta} {result['status']}"

    for r in report["rounds"]:
        lines += [
            f"## {r['run_id']} · {r['decision']}",
            "",
            "|指标|论文|GPT|Claude|人工|原生|MCP|外部|MCP − 原生|",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for key, claim in plan["metrics"].items():
            row = r["metrics"][key]
            cells = [key, f"{claim['value']} {claim['unit']}"]
            cells += [cell(report["comparators"][c][key]) for c in COMPARATORS]
            cells += [cell(row.get(c)) for c in ("native", "mcp", "external")]
            cells.append(str(row.get("mcp_minus_native", "—")))
            lines.append(
                "|"
                + "|".join(s.replace("|", "\\|").replace("\n", " ") for s in cells)
                + "|"
            )
        lines += [
            "",
            "冲突项 " + (", ".join(r["conflicts"]) or "无"),
            "",
            "待核验 " + (", ".join(r["unknown"]) or "无"),
            "",
        ]
        for key, receipt in r["receipts"].items():
            tool = receipt["response"]["tool"]
            note = "既有报告回放" if receipt["mode"] == "replay" else "外部服务调用"
            if (
                receipt["mode"] == "external"
                and r["metrics"][key]["mcp"].get("observed", {}).get("evidence")
                == r["metrics"][key]["external"]["observed"]["evidence"]
            ):
                note += "（与 MCP 列共用回执）"
            lines += [f"{key} · {tool['name']} {tool['version']} · {note}", ""]
        if "stop_reason" in r:
            lines += [f"停止原因 {r['stop_reason']}", ""]
        if r["exploratory"]:
            lines += ["本轮含探索性假设，不作为按原文复现的证据。", ""]
        if "change" in r:
            change = r["change"]
            lines += [
                f"{change['dimension']} / {change['basis']} · {change['reason']} ({change['reference']})",
                "",
            ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument(
        "history", nargs="?", type=Path, help="omit to initialize an empty history"
    )
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    try:
        plan = load(args.plan)
        if not args.history:
            result = {
                "plan_sha256": validate_plan(plan),
                "comparators": {},
                "rounds": [],
            }
        else:
            result = audit(plan, load(args.history), args.history.resolve().parent)
        if args.markdown and args.history:
            print(markdown(result))
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if result.get("decision", "within") == "within" else 1
    except (KeyError, ValueError, OSError, TypeError, OverflowError) as exc:
        print(f"invalid audit: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
