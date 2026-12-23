#!/usr/bin/env python3
"""Compare the pinned beta snapshot with read-only converted official workbooks.

Supply the original XLS files as well as their XLSX conversions so the audit
can report byte hashes separately from the comparison of workbook contents.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

from import_damodaran_beta import BETA_HEADERS, FIELDS, MEMBER_HEADERS, REGION, number


def xls_text(value: object) -> str:
    # xlrd represents numeric XLS cells as floats, including integer SIC codes.
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(float(value))
    return "" if value is None else str(value).strip()


def audit(snapshot_path: Path, beta_xls: Path, beta_xlsx: Path, members_xls: Path, members_xlsx: Path) -> dict:
    snapshot = json.loads(snapshot_path.read_text())
    beta_book = load_workbook(beta_xlsx, read_only=True, data_only=True)
    members_book = load_workbook(members_xlsx, read_only=True, data_only=True)
    try:
        beta_sheet = beta_book["Industry Averages"]
        rows = list(beta_sheet.iter_rows(values_only=True))
        updated = rows[0][1]
        if isinstance(updated, datetime):
            updated = updated.date()
        if isinstance(updated, date):
            updated = updated.isoformat()
        assert rows[0][0] == "Date updated:" and updated == snapshot["as_of_date"]
        assert rows[2][5] == REGION == snapshot["geography"]
        assert list(rows[7][:7]) == BETA_HEADERS
        records = {record["industry"]: record for record in snapshot["industries"]}
        seen = set()
        max_difference = 0.0
        for row_number, values in enumerate(rows[8:], 9):
            if not values[0]:
                continue
            record = records[values[0]]
            seen.add(values[0])
            assert record["source_range"] == f"A{row_number}:G{row_number}"
            assert record["source_firm_count"] == values[1]
            for column, field in enumerate(FIELDS, 2):
                current = None if values[column] is None else number(values[column], f"{column}:{row_number}")
                pinned = record[field]
                assert (current is None) == (pinned is None), (values[0], field, current, pinned)
                if current is not None:
                    max_difference = max(max_difference, abs(current - pinned))
                    assert math.isclose(current, pinned, rel_tol=1e-12, abs_tol=1e-12), (values[0], field)
        assert seen == set(records)

        sheet = members_book["By industry"]
        member_rows = sheet.iter_rows(values_only=True)
        assert list(next(member_rows)[:8]) == MEMBER_HEADERS
        expected = {member["source_row"]: member for record in records.values() for member in record["constituents"]}
        fields = ("name", "ticker", "industry", "primary_sector", "sic", "country", "geography", "sub_group")
        found = set()
        for row_number, values in enumerate(member_rows, 2):
            if values[6] != REGION:
                continue
            member = expected[row_number]
            assert [xls_text(value) for value in values[:8]] == [member[key] for key in fields], row_number
            found.add(row_number)
        assert found == set(expected)
        hashes = {}
        for key, path in (("beta", beta_xls), ("constituents", members_xls)):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            hashes[key] = {"download_sha256": digest, "pinned_sha256": snapshot["sources"][key]["sha256"],
                           "bytes_match_pin": digest == snapshot["sources"][key]["sha256"]}
        return {"status": "passed", "source_date": updated, "region": REGION,
                "industry_rows_compared": len(seen), "regional_members_compared": len(found),
                "maximum_numeric_difference": max_difference, "numeric_tolerance": "1e-12 relative and absolute",
                "source_hashes": hashes,
                "limitation": "Content comparison uses converted workbooks. A different download hash does not establish identity with the original pinned bytes. The membership workbook has no embedded date."}
    finally:
        beta_book.close()
        members_book.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=Path("backend/reference_data/damodaran-2026-rest.json"))
    for name in ("beta-xls", "beta-xlsx", "members-xls", "members-xlsx"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.snapshot, args.beta_xls, args.beta_xlsx, args.members_xls, args.members_xlsx), indent=2))
