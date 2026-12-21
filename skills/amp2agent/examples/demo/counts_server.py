# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Independent fixture: an external repository's aggregate counter exposed via MCP."""

import csv
import hashlib
from pathlib import Path

from mcp.server.fastmcp import FastMCP

app = FastMCP("fixture-coverage")
INPUT = Path(__file__).with_name("counts.csv")


def coverage(path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    return sum(int(row["eligible"]) for row in rows) / sum(
        int(row["total"]) for row in rows
    )


@app.tool()
def read_evaluation(run_id: str) -> dict[str, object]:
    """Report the fixture's aggregate coverage for its one known run."""
    if run_id != "round-0":
        raise ValueError("unknown run")
    return {
        "run_id": run_id,
        "metric": "coverage",
        "tool": {
            "category": "sequence",
            "name": "fixture-coverage",
            "version": "1.0",
            "weights": "not applicable",
            "parameters": {"aggregation": "micro"},
            "input_sha256": hashlib.sha256(INPUT.read_bytes()).hexdigest(),
        },
        "result": {
            "value": coverage(INPUT),
            "unit": "fraction",
            "population": "test-v1",
            "statistic": "micro",
        },
    }


if __name__ == "__main__":
    app.run(transport="stdio")
