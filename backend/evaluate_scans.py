"""Evaluate saved reports against independently verified labels, without sending photos."""
import csv
import json
import sys
from pathlib import Path


def evaluate(scans, labels):
    reports = {s["id"]: s for s in scans if s.get("analysis", {}).get("mode") in ("identify", "health")}
    stats = {name: [0, 0, 0] for name in ("species", "health", "condition")}
    for row in labels:
        scan = reports[row["id"]]
        outputs = {"species": scan.get("scientific_name") or (scan["plant_name"] if scan["analysis"].get("match") else None), "condition": scan["analysis"].get("condition"),
                   "health": {"Healthy": "healthy", "Possible issue": "unhealthy"}.get(scan["status"])}
        for task, value in outputs.items():
            actual = row[task].strip().casefold()
            if not actual:
                continue
            counts = stats[task]
            counts[0] += 1
            if value:
                counts[1] += 1
                counts[2] += int(value.strip().casefold() == actual)
    return stats


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python evaluate_scans.py export.json labels.csv")
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    with open(sys.argv[2], encoding="utf-8-sig", newline="") as f:
        results = evaluate(data["scans"] if isinstance(data, dict) else data, csv.DictReader(f))
    for task, (total, answered, correct) in results.items():
        print(f"{task}: {correct}/{answered} correct among predictions, "
              f"{total - answered} inconclusive, {total} labelled cases")
