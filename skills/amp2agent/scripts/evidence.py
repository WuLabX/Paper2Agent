"""Shared, fail-closed contract for aggregate AMP evaluation reports."""

import hashlib
import json
import math
import re
from pathlib import Path

CATEGORIES = ("activity", "safety", "physicochemical", "sequence", "structure")
SPEC = ("category", "name", "version", "weights", "parameters", "input_sha256")
CONTEXT = ("unit", "population", "statistic")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def obj(value, label):
    require(isinstance(value, dict), f"{label} must be an object")
    return value


def text(value, label):
    require(isinstance(value, str) and value.strip(), f"missing {label}")
    return value


def number(value):
    require(
        type(value) in (float, int) and math.isfinite(value), "expected finite number"
    )
    return value


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"duplicate field: {k}")
        result[k] = v
    return result


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    data = json.loads(Path(path).read_bytes(), object_pairs_hook=unique)
    canonical(data)  # reject NaN, Infinity and overflowing floats, even in parameters
    return obj(data, str(path))


def local(root, name):
    path = (root / text(name, "file")).resolve()
    require(
        not Path(name).is_absolute() and path.is_relative_to(root.resolve()),
        "unsafe path",
    )
    return path


def check_spec(spec):
    obj(spec, "tool")
    require(set(spec) == set(SPEC), f"tool fields must be {SPEC}")
    require(spec["category"] in CATEGORIES, "unknown tool category")
    for k in ("name", "version", "weights"):
        text(spec[k], k)
    obj(spec["parameters"], "parameters")
    require(
        re.fullmatch("[a-f0-9]{64}", text(spec["input_sha256"], "input_sha256")),
        "bad input hash",
    )


def read_report(path):
    """One immutable JSON summary for one external invocation, never a command."""
    report = load(path)
    require(
        set(report) == {"run_id", "tool", "metric", "result"},
        "unexpected report fields",
    )
    text(report["run_id"], "run_id")
    text(report["metric"], "metric")
    check_spec(report["tool"])
    result = obj(report["result"], "result")
    require(set(result) == {*CONTEXT, "value"}, "unexpected result fields")
    for k in CONTEXT:
        text(result[k], k)
    number(result["value"])
    return report


def checked_receipt(root, name, run_id, metric):
    path = local(root, name)
    receipt = load(path)
    require(receipt["method"] == "read_evaluation", "wrong MCP method")
    text(receipt["called_at"], "called_at")
    server = text(receipt["server"], "server")
    require(
        receipt["mode"] == ("replay" if server == "Amp2Agent-report" else "external"),
        "receipt mode does not match the server",
    )
    raw = local(path.parent, receipt["raw"])
    require(digest(raw.read_bytes()) == receipt["sha256"], "changed external output")
    data = read_report(raw)
    require(
        canonical(data) == canonical(receipt["response"]), "MCP differs from raw result"
    )
    require(
        data["run_id"] == run_id and data["metric"] == metric, "wrong run or metric"
    )
    return receipt
