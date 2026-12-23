"""Conservative annual movement comparisons for checked financial metrics."""

import calendar
import math
import re

from financial_reconciliation import financial_period_end_date, is_explicit_annual_period


def historical_movements(periods: list[str], labels: dict[str, str], metrics: list[dict],
                         source_labels: dict | None = None, source_documents: dict | None = None) -> dict:
    """Compare the latest two dated annual periods without filling missing values.

    Source labels must establish the cutoff. A 52/53-week year or a changed
    reporting date requires manual review. Balance-only measures can use dated
    snapshots. Cash-flow measures also require explicit annual duration.
    """
    unavailable = {"status": "not_comparable", "rows": []}
    if len(periods) < 2:
        return unavailable
    if any("mixed source periods" in labels.get(period, period).lower() for period in periods):
        return unavailable
    dated = [(financial_period_end_date(labels.get(period, period)), period, labels.get(period, period)) for period in periods]
    if any(item[0] is None for item in dated):
        if not all(re.fullmatch(r"FY\d{4}", period) for period in periods):
            return unavailable
        dated.sort(key=lambda item: item[1])
        dated = dated[-2:]
    else:
        dated.sort(key=lambda item: item[0])
    comparative = any(item[0] is None for item in dated[-2:])
    if comparative:
        # Preserve year-only comparative headings as printed. Only the latest
        # two consecutive FY columns can be compared, and only from one file.
        if not all(re.fullmatch(r"FY\d{4}", period) for period in periods):
            return unavailable
        dated.sort(key=lambda item: item[1])
        previous, latest = dated[-2:]
        prior_year = int(previous[1][2:])
        current_year = int(latest[1][2:])
        if (current_year != prior_year + 1 or latest[0] is None or latest[0].year != current_year
                or not _year_only(previous[2], prior_year)):
            return unavailable
    else:
        dated.sort(key=lambda item: item[0])
        previous, latest = dated[-2:]
        start, end = previous[0], latest[0]
        same_day = start.day == end.day
        both_month_end = (start.day == calendar.monthrange(start.year, start.month)[1]
                          and end.day == calendar.monthrange(end.year, end.month)[1])
        if (end.year != start.year + 1 or end.month != start.month or not (same_day or both_month_end)
                or (len(dated) > 2 and dated[-3][0] == start)):
            return unavailable

    rows = []
    year_only_comparison = comparative
    for metric in metrics:
        if metric.get("kind") != "amount":
            continue
        # The overall period label can come from a different statement. Each
        # measure must establish its own cutoff, and cash flows must be annual.
        is_flow = metric["key"] in {"revenue", "reported_ebitda", "operating_cash_flow", "operating_plus_investing_cash_flow"}
        measure_labels = (source_labels or {}).get(metric["key"], {})
        prior_year = int(previous[1][2:]) if re.fullmatch(r"FY\d{4}", previous[1]) else (
            previous[0].year if previous[0] else None)
        prior_labels = measure_labels.get(previous[1], set())
        prior_year_only = bool(prior_year and prior_labels and all(_year_only(label, prior_year) for label in prior_labels))
        if comparative or prior_year_only:
            documents = (source_documents or {}).get(metric["key"], {})
            prior_docs, current_docs = (documents.get(item[1], set()) for item in (previous, latest))
            if len(prior_docs) != 1 or None in prior_docs or prior_docs != current_docs:
                continue
        def valid_label(label, item):
            if "mixed source periods" in label.lower():
                return False
            if (comparative or prior_year_only) and item is previous:
                return _year_only(label, prior_year)
            return (financial_period_end_date(label) == item[0]
                    and (not is_flow or is_explicit_annual_period(label)))
        if any(not measure_labels.get(item[1]) or any(not valid_label(label, item)
               for label in measure_labels[item[1]]) for item in (previous, latest)):
            continue
        prior_key, current_key = previous[1], latest[1]
        if any(metric["statuses"].get(key) != "available" for key in (prior_key, current_key)):
            continue
        currency = metric["currencies"].get(prior_key)
        if not currency or len(currency) != 3 or not currency.isalpha() or currency != metric["currencies"].get(current_key):
            continue
        before, after = (metric["values"].get(key) for key in (prior_key, current_key))
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in (before, after)):
            continue
        change = after - before
        percent = change / before * 100 if before > 0 and after >= 0 else None
        if not math.isfinite(change) or (percent is not None and not math.isfinite(percent)):
            continue
        rows.append({"key": metric["key"], "label": metric["label"], "currency": currency,
                     "previous": before, "current": after, "change": round(change, 4),
                     "change_pct": round(percent, 2) if percent is not None else None})
        year_only_comparison = year_only_comparison or prior_year_only
    return {"status": "available" if rows else "not_comparable", "basis": "reported_year_comparative" if year_only_comparison else "dated",
            "previous_label": f"FY{prior_year}" if year_only_comparison else previous[2],
            "current_label": latest[2], "rows": rows}


def _year_only(label: str, year: int) -> bool:
    return bool(re.fullmatch(rf"(?:FY\s*)?{year}(?:\s*\(restated\))?", str(label).strip(), re.IGNORECASE))


def movement_report_schedule(movements: dict) -> tuple[dict | None, str]:
    """Format the checked review values for report HTML and PDF schedules."""
    if movements.get("status") != "available" or not movements.get("rows"):
        return None, ""
    prior, current = movements["previous_label"], movements["current_label"]
    def amount(value, currency):
        return f"{currency} {value:,.2f}"
    rows = [[row["label"], amount(row["previous"], row["currency"]), amount(row["current"], row["currency"]),
             amount(row["change"], row["currency"]),
             f"{row['change_pct']:.2f}%" if row["change_pct"] is not None else "Not meaningful"]
            for row in movements["rows"]]
    basis = ("Some prior source columns give only a year. For those measures both columns come from the same document, "
             "but the prior cutoff is unconfirmed. Check the original comparative headings and restatements before relying on the change."
             if movements.get("basis") == "reported_year_comparative" else
             "The dated cutoffs are one year apart. Income and cash-flow measures cover full years.")
    note = (f"Historical movement basis. Prior {prior}; latest {current}. {basis} "
            "Changes are latest less prior. Percentage changes require a positive prior and non-negative latest amount.")
    def period_header(label):
        match = re.search(r"\b(FY\s*)?((?:19|20)\d{2})\b", label, re.IGNORECASE)
        return ("FY" if match and match.group(1) else "") + match.group(2) if match else label
    return {"headers": ["Measure", f"Prior ({period_header(prior)})", f"Latest ({period_header(current)})",
                        "Change", "Change (%)"], "rows": rows}, note


def attach_movement_report_schedule(content: dict, report_type: str, financial_rows: list[dict]) -> tuple[dict | None, str]:
    """Attach a server-built schedule to both report formats after generation."""
    from financial_metrics import build_balance_sheet_cash_flow_model

    section_key = {"valuation_advisory": "financial_performance",
                   "bank_credit_paper": "financial_performance_forecast"}.get(report_type)
    if not section_key or not isinstance(content.get(section_key), dict):
        return None, ""
    model = build_balance_sheet_cash_flow_model(financial_rows)
    table, note = movement_report_schedule(model.get("annual_movements") or {})
    section = content[section_key]
    section.pop("historical_movement_table", None)
    if table:
        section["historical_movement_table"] = table
        section["narrative"] = str(section.get("narrative") or "") + "\n\n" + note
    return table, note


def validate_movement_report_schedule(content: dict, report_type: str, expected: dict | None, note: str) -> None:
    section_key = {"valuation_advisory": "financial_performance",
                   "bank_credit_paper": "financial_performance_forecast"}.get(report_type)
    if not section_key:
        return
    section = content.get(section_key) or {}
    if not isinstance(section, dict) or section.get("historical_movement_table") != expected:
        raise ValueError("Historical movement schedule differs from the checked financial statements.")
    if note and note not in str(section.get("narrative") or ""):
        raise ValueError("Historical movement schedule is missing its reporting-period disclosure.")
