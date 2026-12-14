"""Audit one published proportion against independently recorded evidence."""
import argparse
import json
from decimal import Decimal
from pathlib import Path

DIMENSIONS = ("task", "representation", "mechanism", "training", "constraints")
SOURCES = ("paper", "code", "run")


def present(value):
    return isinstance(value, str) and bool(value.strip())


def rate(value, field):
    if value is None:
        return None
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError(f"{field} must be a fraction in [0, 1]")
    return Decimal(str(value))


def audit(data):
    if not isinstance(data, dict) or not present(data.get("metric")):
        raise ValueError("metric is required")
    issues = []
    for dim in DIMENSIONS:
        row = data.get(dim) or {}
        if not isinstance(row, dict):
            raise ValueError(dim)
        values = set()
        for source in SOURCES:
            entry = row.get(source)
            if not (isinstance(entry, list) and len(entry) == 2
                    and all(present(item) for item in entry)):
                issues.append(f"missing:{dim}.{source}")
            else:
                values.add(entry[0].strip())
        if len(values) > 1:
            issues.append(f"conflict:{dim}")

    ref, observed, tol = (rate(data.get(k), k) for k in
                          ("reference", "reported", "tolerance"))
    for key in ("reference", "reported", "tolerance"):
        if data.get(key) is None or not present(data.get(key + "_source")):
            issues.append("missing:" + key)
    counts = data.get("counts")
    if not isinstance(counts, dict) or not present(counts.get("source")):
        issues.append("missing:counts")
    else:
        n, total = counts.get("positive"), counts.get("total")
        if type(n) is not int or type(total) is not int or not 0 <= n <= total or not total:
            raise ValueError("expected integer counts 0 <= positive <= total, total > 0")

    result = {"metric": data["metric"], "branch": "correction", "issues": issues,
              "reported": data.get("reported"), "reference": data.get("reference"),
              "status": "review"}
    if issues:
        return result

    actual = Decimal(n) / total
    result.update(recomputed=float(actual), absolute_error=float(abs(actual - ref)))
    if abs(observed - actual) > Decimal("1e-12"):
        issues.append("reported_count_mismatch")
        result["proposed_correction"] = float(actual)
    if abs(actual - ref) > tol:
        issues.append("outside_tolerance")
    if not issues:
        result.update(branch="standard", status="passed")
    return result


def review_rounds(records):
    """Replay baseline plus at most three externally documented revisions."""
    if not 1 <= len(records) <= 4:
        raise ValueError("expected baseline plus at most three revisions")
    history = []
    baseline = records[0]
    frozen = ("metric", "reference", "reference_source", "tolerance", "tolerance_source")
    for index, record in enumerate(records):
        result = audit(record)
        if index:
            if any(record.get(k) != baseline.get(k) for k in frozen):
                raise ValueError("metric, reference and tolerance must stay fixed")
            if not present(record.get("revision_source")):
                raise ValueError("revision_source required")
            result["revision_source"] = record["revision_source"]
        history.append(result)
        if not result["issues"]:
            stop = "passed"
            break
        if any(all(prev.get(k) == result.get(k) for k in
                   ("issues", "reported", "recomputed")) for prev in history[:-1]):
            stop = "repeated_discrepancy"
            break
    else:
        stop = "budget_reached" if len(history) == 4 else "awaiting_evidence"
    return {**history[-1], "history": history, "stop": stop}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        report = review_rounds([json.loads(path.read_text(encoding="utf-8")) for path in args.input])
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(int(bool(report["issues"])))
