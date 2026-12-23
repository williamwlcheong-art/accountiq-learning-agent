"""Verify sector turnover histories against the pinned Stats NZ BFD workbook.

Supply the downloaded workbook and the published manufacturing total from the
release table. The workbook is read locally and the snapshot is never changed.
"""
import argparse
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook


def audit_bfd(snapshot: dict, workbook_path: Path, published_manufacturing: int) -> dict:
    audit = snapshot["source_audit"]
    digest = hashlib.sha256(workbook_path.read_bytes()).hexdigest()
    if digest != audit["official_bfd_workbook_sha256"]:
        raise ValueError("Workbook SHA-256 does not match the snapshot source vintage.")
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        rows = list(workbook["Table 2"].values)
    finally:
        workbook.close()
    years = rows[4]
    months = rows[5]
    columns = []
    year = None
    for index, month in enumerate(months):
        if years[index] is not None and str(years[index]).isdigit():
            year = int(years[index])
        if year and month in ("Mar", "Jun", "Sep", "Dec"):
            columns.append((index, f"{month} {year % 100:02d}"))
    if len(columns) < 9:
        raise ValueError("Table 2 does not contain nine dated quarterly observations.")
    columns = columns[-9:]
    source_rows = {}
    for row in rows[7:]:
        if isinstance(row[0], str) and row[0].startswith("Percentage change"):
            break
        if len(row) > 2 and isinstance(row[2], str) and row[2].startswith("SF1"):
            source_rows.setdefault("BDCQ." + row[2], []).append(row)

    def values(identifier):
        matches = source_rows.get(identifier, [])
        if not matches or any(match != matches[0] for match in matches[1:]):
            raise ValueError(f"Missing or ambiguous source series {identifier}.")
        result = [matches[0][index] for index, _period in columns]
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in result):
            raise ValueError(f"Non-numeric source observation in {identifier}.")
        return result

    checked = 0
    for sector, entry in snapshot["sector_scale"].items():
        measure = entry.get("broad_comparator", entry)
        if "series" not in measure:
            raise ValueError(f"Missing sector turnover series for {sector}.")
        series = measure["series"]
        if [item["period"] for item in series] != [period for _, period in columns]:
            raise ValueError(f"Quarter labels differ for {sector}.")
        if sector == "manufacturing":
            components = [values(identifier) for identifier in audit["manufacturing_component_series_identifiers"]]
            expected = [sum(component[i] for component in components) for i in range(9)]
            if expected[-1] != audit["manufacturing_latest_component_sum_nzd_m"]:
                raise ValueError("Manufacturing component reconciliation differs.")
            if published_manufacturing != audit["manufacturing_release_at_a_glance_total_nzd_m"]:
                raise ValueError("Published manufacturing total differs from the recorded release value.")
            expected[-1] = published_manufacturing
        else:
            expected = values(measure["series_reference"])
        for item, value in zip(series, expected, strict=True):
            if item["value"] != value:
                raise ValueError(f"{sector} {item['period']}: snapshot {item['value']} differs from source {value}.")
            checked += 1
    return {"snapshot_id": snapshot["snapshot_id"], "workbook_sha256": digest,
            "sector_observations_matched": checked,
            "published_manufacturing_latest_nzd_m": published_manufacturing}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--published-manufacturing-latest", type=int, required=True,
                        help="NZD million from the separate Stats NZ release-at-a-glance table")
    args = parser.parse_args()
    print(json.dumps(audit_bfd(json.loads(args.snapshot.read_text()), args.workbook,
                               args.published_manufacturing_latest), indent=2))
