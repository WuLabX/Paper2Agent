# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Run a published table arithmetic check over MCP, keeping every evidence file."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from summary import summarize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from amp_audit import audit, markdown, validate_plan
from external_mcp import collect

app = FastMCP("published-column-mean")


@app.tool()
def read_evaluation(run_id: str) -> dict[str, object]:
    """Return the mean of the published Table 4 FBGAN columns, with provenance."""
    if run_id != "table4-check":
        raise ValueError("unknown run")
    return summarize()


def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


async def run(folder):
    folder.mkdir(parents=True, exist_ok=False)
    plan = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
    fingerprint = validate_plan(plan)
    save(folder / "plan.json", plan)
    raw = folder / "native.json"
    native = summarize()
    save(raw, native)
    receipt = await asyncio.wait_for(
        collect(raw, [sys.executable, str(HERE / "demo.py"), "--serve"]), timeout=60
    )
    save(folder / "call.receipt.json", receipt)
    facts = {
        "evaluation": "unweighted mean of three published classifier percentages",
        "task": "published aggregate arithmetic",
        "representation": "three percentages",
        "model": "FBGAN row",
        "training": "not applicable to arithmetic",
        "constraints": "RF, SVM, ANN only",
    }
    run_record = {
        "run_id": "table4-check",
        "conditions": {
            k: {
                "actual": v,
                "code": "summary.py / summarize",
                "execution": "native.json + call.receipt.json",
            }
            for k, v in facts.items()
        },
        "native": {"reported_mean": dict(native["result"], evidence="native.json")},
        "mcp": {
            "reported_mean": dict(
                receipt["response"]["result"], evidence="call.receipt.json"
            )
        },
        "external": {"reported_mean": "call.receipt.json"},
    }
    history = {"plan_sha256": fingerprint, "rounds": [run_record]}
    save(folder / "history.json", history)
    report = audit(plan, history, folder)
    save(folder / "audit.json", report)
    view = markdown(report)
    (folder / "comparison.md").write_text(view, encoding="utf-8")
    print(view)
    print(folder.resolve())
    # The demo succeeds only when the arithmetic agrees AND the audit withholds a pass.
    row = report["rounds"][0]["metrics"]["reported_mean"]
    if (
        report["decision"] != "pending"
        or row["mcp"]["delta"] != 0
        or row["mcp_minus_native"] != 0
    ):
        raise ValueError("unexpected table audit")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--serve", action="store_true")
    mode.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.serve:
        app.run(transport="stdio")
    else:
        asyncio.run(run(args.output))
