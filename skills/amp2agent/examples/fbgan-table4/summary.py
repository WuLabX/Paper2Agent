"""Arithmetic check of an existing three-column table. No predictor required."""

import csv
import hashlib
from decimal import Decimal
from pathlib import Path

SOURCE = Path(__file__).with_name("table4.csv")


def summarize(path=SOURCE):
    with path.open(encoding="utf-8", newline="") as stream:
        (row,) = csv.DictReader(stream)
    if row["row"] != "FBGAN":
        raise ValueError("expected the FBGAN row")
    columns = ("RF", "SVM", "ANN")
    values = [Decimal(row[key]) for key in columns]
    if not all(0 <= x <= 100 for x in values):
        raise ValueError("invalid percentage")
    return {
        "run_id": "table4-check",
        "metric": "reported_mean",
        "tool": {
            "name": "published-column-mean",
            "version": "1",
            "weights": "not applicable",
            "parameters": {"columns": list(columns)},
            "category": "activity",
            "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        },
        "result": {
            "value": float(sum(values) / len(values)),
            "unit": "percent",
            "population": "Table 4 / FBGAN",
            "statistic": "unweighted mean of three published classifier percentages",
        },
    }
