"""Check a market snapshot against the downloaded Stats NZ trade workbook."""
import argparse
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook


def audit_trade(snapshot_path: Path, workbook_path: Path) -> dict:
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    audit = snapshot["source_audit"]["trade_workbook_audit"]
    digest = hashlib.sha256(workbook_path.read_bytes()).hexdigest()
    if digest != audit["sha256"]:
        raise ValueError("Workbook SHA-256 does not match the snapshot audit.")
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    observations = {}
    year = None
    for row in workbook[audit["sheet"]].values:
        if str(row[0]).isdigit():
            year = int(row[0])
        if year and row[1] in ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec") and isinstance(row[3], (int, float)):
            observations[f"{row[1]} {year % 100:02d}"] = row
    chart = next(item for item in snapshot["charts"] if item["id"] == "merchandise_trade")
    names = ("Goods exports (fob)", "Goods imports (cif)", "Goods trade balance (exports fob less imports cif)")
    count = 0
    for column, name in enumerate(names, 3):
        series = next(item for item in chart["series"] if item["name"] == name)
        for point in series["values"]:
            if point["value"] != observations[point["period"]][column]:
                raise ValueError(f"{name}, {point['period']} differs from workbook column {column + 1}.")
            count += 1
    latest = chart["series"][0]["values"][-1]["period"]
    row = observations[latest]
    context = snapshot["sector_scale"]["import_distribution"]["secondary_context"]
    actual = (context["annual_exports_nzd_b"], context["value_nzd_b"], context["annual_balance_nzd_b"])
    expected = tuple(row[column] / 1000 for column in (9, 10, 11))
    if actual != expected:
        raise ValueError("Annual exports, imports or balance differ from Table 1.02 columns 10–12.")
    indicator = next(item for item in snapshot["macro_indicators"] if item["id"] == "goods_trade_balance")
    if indicator["value"] != row[5]:
        raise ValueError("Monthly trade indicator differs from Table 1.02.")
    return {"sha256": digest, "monthly_observations": count, "annual_observations": 3,
            "latest_period": latest, "monthly_balance_nzd_m": row[5]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--workbook", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit_trade(args.snapshot, args.workbook), indent=2))
