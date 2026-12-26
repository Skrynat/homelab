#!/usr/bin/env python3
"""Reproduce the report's throughput table from the published CSV (stdlib only)."""
import csv
from collections import defaultdict
from pathlib import Path

DEPTHS = (0, 4096, 8192, 16384, 24576, 31744)
data = defaultdict(list)
with Path(__file__).with_name("master-results.csv").open() as f:
    for row in csv.DictReader(f):
        data[row["model"]].append(row)

def rate(row):
    return float(row["tg"]) if row["status"] == "ok" else float("-inf")

def fmt(row):
    return f"{rate(row):.2f}" if row["status"] == "ok" else "Failed"

print("| Model | Tests | Peak TG | 0 | 4K | 8K | 16K | 24K | 31K | Stability TG |")
print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for model, rows in sorted(data.items()):
    name = model.split("--")[0]
    stable = max((r for r in rows if r["stage"].startswith("stability_")), key=rate)
    number = stable["stage"].split("_")[-1]
    final = {int(r["depth"]): r for r in rows if r["stage"] == f"final_{number}"}
    values = [name, str(len(rows)), fmt(max(rows, key=rate))]
    values += [fmt(final[d]) for d in DEPTHS] + [fmt(stable)]
    print("| " + " | ".join(values) + " |")
