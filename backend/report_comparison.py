"""Conservative comparisons of published valuation summary cells."""

import re


NZD_REPORTING_NOTE = (
    "Reporting currency: NZD. Company financial amounts and modelled values use "
    "New Zealand dollars. A dollar sign in these sections denotes NZD unless another "
    "currency is explicitly identified."
)

_WHOLE_DOLLARS = re.compile(r"\$(-?(?:0|[1-9]\d*|[1-9]\d{0,2}(?:,\d{3})+))\Z")


def has_nzd_basis(sections: dict) -> bool:
    """Require the generated report's explicit currency disclosure."""
    if not isinstance(sections, dict):
        return False
    return all(
        isinstance(sections.get(key), dict)
        and NZD_REPORTING_NOTE in str(sections[key].get("narrative") or "")
        for key in ("financial_performance", "dcf_analysis")
    )


def _whole_dollars(cell: str) -> int | None:
    match = _WHOLE_DOLLARS.fullmatch(cell)
    if not match or len(match[1]) > 20:
        return None
    amount = int(match[1].replace(",", ""))
    return amount if abs(amount) <= 2**53 - 1 else None


def equity_changes(first: dict, second: dict, *, comparable_basis: bool) -> dict | None:
    """Subtract displayed whole-dollar equity values, preserving missing values."""
    if not comparable_basis or first.keys() != second.keys():
        return None
    changes = {}
    for label in first:
        before = _whole_dollars(first[label][-1])
        after = _whole_dollars(second[label][-1])
        delta = after - before if before is not None and after is not None else None
        changes[label] = delta if delta is not None and abs(delta) <= 2**53 - 1 else None
    return changes


def valuation_comparison_rows(sections: dict) -> dict:
    """Read an unambiguous published valuation summary for comparison."""
    headers = ["Method / scenario", "Scenario / input", "Enterprise value",
               "Equity value before marketability discount", "Marketability discount",
               "Indicated equity value"]
    labels = {"DCF - low valuation", "DCF - midpoint", "DCF - high valuation",
              "Multiples - low", "Multiples - midpoint", "Multiples - high"}
    try:
        table = sections["valuation_summary"]["table"]
        if table["headers"] != headers or not isinstance(table["rows"], list):
            raise ValueError("Unrecognised valuation table")
        rows = {}
        for row in table["rows"]:
            if (not isinstance(row, list) or len(row) != len(headers)
                    or any(not isinstance(cell, str) for cell in row)):
                raise ValueError("Invalid valuation row")
            if row[0] in labels:
                if row[0] in rows:
                    raise ValueError("Duplicate valuation scenario")
                rows[row[0]] = row[1:]
        if rows.keys() != labels:
            raise ValueError("Incomplete valuation table")
        return rows
    except (KeyError, TypeError) as exc:
        raise ValueError("Incomplete valuation table") from exc


def credit_comparison_sections(sections: dict) -> dict:
    """Return published credit schedules without reinterpreting their figures."""
    specifications = {
        "screening": ("executive_summary", ["Metric", "Base case", "Threshold / interpretation", "Comment"],
                      {"Latest uploaded EBITDA", "Requested senior debt", "Gross screening debt ceiling"}),
        "facility": ("facilities_requested", ["Facility term", "Proposed / supplied detail", "Credit treatment"],
                     {"Amount requested", "Term", "Repayment profile"}),
    }
    result = {}
    for name, (section, headers, required) in specifications.items():
        try:
            table = sections[section]["table"]
            rows = table["rows"]
            if (table["headers"] != headers or not isinstance(rows, list) or not rows
                    or any(not isinstance(row, list) or len(row) != len(headers)
                           or any(not isinstance(cell, str) for cell in row) or not row[0].strip()
                           for row in rows)
                    or len({row[0] for row in rows}) != len(rows)
                    or not required.issubset({row[0] for row in rows})):
                raise ValueError("Unrecognised credit table")
        except (KeyError, TypeError) as exc:
            raise ValueError("Incomplete credit tables") from exc
        result[name] = {"headers": headers, "rows": rows}
    return result
