#!/usr/bin/env python3
"""Import the supplied Damodaran XLS snapshots; never estimate missing betas.

Requires xlrd 2.x only for this offline import. The application reads the JSON
snapshot without an Excel dependency. Source workbooks are opened read-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


REGION = "Australia, NZ and Canada"
BETA_HEADERS = [
    "Industry Name", "Number of firms", "Average Unlevered Beta",
    "Average Levered Beta", "Average correlation with the market",
    "Total Unlevered Beta", "Total Levered Beta",
]
MEMBER_HEADERS = [
    "Company Name", "Exchange:Ticker", "Industry Group", "Primary Sector",
    "SIC Code", "Country", "Broad Group", "Sub Group",
]
FIELDS = [
    "market_unlevered_beta", "market_levered_beta", "market_correlation",
    "total_unlevered_beta", "total_levered_beta",
]


def number(value: object, cell: str) -> float | None:
    if str(value).strip().upper() in {"NA", "N/A", ""}:
        return None
    # xlrd returns percentage-formatted cells as fractions. Text percentages
    # are accepted explicitly; a numeric 14.7 is never guessed to mean 14.7%.
    try:
        result = float(value[:-1]) / 100 if isinstance(value, str) and value.endswith("%") else float(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid numeric value at {cell}: {value!r}") from exc
    if not math.isfinite(result):
        raise ValueError(f"Non-finite numeric value at {cell}")
    return result


def validate_ratios(record: dict, row: int) -> None:
    correlation = record["market_correlation"]
    if correlation is not None and not 0 <= correlation <= 1:
        raise ValueError(f"Industry Averages!E{row}: correlation must be a fraction in [0, 1]")
    for market, total in [("market_unlevered_beta", "total_unlevered_beta"),
                          ("market_levered_beta", "total_levered_beta")]:
        if record[total] is None:
            continue
        if record[market] is None or not correlation:
            raise ValueError(f"Industry Averages row {row}: total beta lacks its market beta/correlation")
        if not math.isclose(record[total], record[market] / correlation, rel_tol=1e-9, abs_tol=1e-10):
            raise ValueError(f"Industry Averages row {row}: {total} does not equal market beta / correlation")


def import_workbooks(beta_path: Path, members_path: Path) -> dict:
    try:
        import xlrd
    except ImportError as exc:
        raise RuntimeError("Offline XLS import requires xlrd>=2.0.2; the application itself does not.") from exc

    book = xlrd.open_workbook(beta_path)
    sheet = book.sheet_by_name("Industry Averages")
    if sheet.row_values(7)[:7] != BETA_HEADERS:
        raise ValueError("Beta schema changed: expected Industry Averages!A8:G8 headers")
    if sheet.cell_value(0, 0) != "Date updated:":
        raise ValueError("Beta schema changed: expected date at Industry Averages!B1")
    as_of = xlrd.xldate_as_datetime(sheet.cell_value(0, 1), book.datemode).date().isoformat()
    if sheet.cell_value(2, 5) != REGION:
        raise ValueError(f"Expected {REGION!r} at Industry Averages!F3; do not combine regional datasets")

    industries: list[dict] = []
    names: set[str] = set()
    for index in range(8, sheet.nrows):
        values = sheet.row_values(index)
        name = str(values[0]).strip()
        if not name:
            continue
        row = index + 1
        if name in names:
            raise ValueError(f"Duplicate industry at Industry Averages!A{row}: {name}")
        names.add(name)
        count = number(values[1], f"B{row}")
        if count is None or count < 0 or not count.is_integer():
            raise ValueError(f"Invalid firm count at Industry Averages!B{row}")
        record = {
            "industry": name, "source_firm_count": int(count),
            "is_aggregate": name.startswith("Total Market"),
            **{field: number(values[column], f"{chr(65 + column)}{row}")
               for column, field in enumerate(FIELDS, start=2)},
            "source_range": f"A{row}:G{row}",
            "source_cells": {"industry": f"A{row}", "source_firm_count": f"B{row}",
                             **{field: f"{chr(65 + column)}{row}"
                                for column, field in enumerate(FIELDS, start=2)}},
            "constituents": [],
        }
        validate_ratios(record, row)
        industries.append(record)

    member_sheet = xlrd.open_workbook(members_path).sheet_by_name("By industry")
    if member_sheet.row_values(0)[:8] != MEMBER_HEADERS:
        raise ValueError("Constituent schema changed: expected By industry!A1:H1 headers")
    by_name = {record["industry"]: record for record in industries}
    unmatched = []
    for index in range(1, member_sheet.nrows):
        values = [str(value).strip() for value in member_sheet.row_values(index)[:8]]
        if values[6] != REGION:
            continue
        if values[5] not in {"Australia", "New Zealand", "Canada"}:
            raise ValueError(f"By industry row {index + 1}: country conflicts with regional grouping")
        member = dict(zip(
            ["name", "ticker", "industry", "primary_sector", "sic", "country", "geography", "sub_group"], values,
        ))
        member["source_range"] = f"A{index + 1}:H{index + 1}"
        member["source_row"] = index + 1
        if values[2] not in by_name:
            unmatched.append(member)
        else:
            by_name[values[2]]["constituents"].append(member)

    discrepancies = []
    for record in industries:
        count = len(record["constituents"])
        record["constituent_count"] = count
        # Aggregate rows are preserved as supplied data, but not offered as a
        # substitute for an operating industry's beta or estimated membership.
        difference = None if record["is_aggregate"] else count - record["source_firm_count"]
        record["constituent_count_difference"] = difference
        if difference:
            discrepancies.append({"industry": record["industry"],
                                  "beta_firm_count": record["source_firm_count"],
                                  "membership_count": count, "difference": difference})

    def provenance(path: Path, **metadata: object) -> dict:
        return {"filename": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), **metadata}

    return {
        "schema_version": 1,
        "dataset_id": f"damodaran-{as_of[:4]}-rest",
        "as_of_date": as_of,
        "geography": REGION,
        "beta_definition": "Total Unlevered Beta = Average Unlevered Beta / Average correlation with the market",
        "investor_basis": "Completely undiversified investor",
        "sources": {
            "beta": provenance(beta_path, sheet=sheet.name, header_range="A8:G8", date_cell="B1",
                               region_cell="F3", data_range=f"A9:G{sheet.nrows}", as_of_date=as_of,
                               url="https://pages.stern.nyu.edu/~adamodar/pc/datasets/totalbetaRest.xls"),
            "constituents": provenance(members_path, sheet=member_sheet.name, header_range="A1:H1",
                                       data_range=f"A2:H{member_sheet.nrows}", as_of_date=None,
                                       date_basis="Supplied FY26 companion workbook; no date embedded in this sheet",
                                       url="https://pages.stern.nyu.edu/~adamodar/pc/datasets/indname.xls"),
        },
        "membership_limitation": (
            "The companion company list identifies regional industry membership. Its date is not embedded, "
            "and the beta estimation sample may exclude companies without usable returns. A matching count "
            "does not independently prove which returns entered the estimate; differences are disclosed."
        ),
        "count_discrepancies": discrepancies,
        "unmatched_regional_constituents": unmatched,
        "industries": industries,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--beta", required=True, type=Path)
    parser.add_argument("--constituents", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path("backend/reference_data/damodaran-2026-rest.json"))
    args = parser.parse_args()
    result = import_workbooks(args.beta, args.constituents)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Imported {len(result['industries'])} industry/aggregate rows; "
          f"{sum(row['constituent_count'] for row in result['industries'])} regional companies; "
          f"{len(result['count_discrepancies'])} disclosed count differences; as of {result['as_of_date']}.")


if __name__ == "__main__":
    main()
