"""Select published report rows for the report status page."""

from report_comparison import NZD_REPORTING_NOTE


def published_report_glance(report_type: str, content: object) -> dict | None:
    if not isinstance(content, dict):
        return None
    summary = content.get("executive_summary")
    table = summary.get("table") if isinstance(summary, dict) else None
    if not isinstance(table, dict):
        return None
    headers, rows = table.get("headers"), table.get("rows")
    if report_type == "valuation_advisory":
        expected_headers = ["Indicative valuation", "High valuation", "Midpoint", "Low valuation"]
        labels = (
            "Enterprise value before marketability discount",
            "Less: net debt", "Add: net cash",
            "Indicative equity value after marketability discount",
        )
    elif report_type == "bank_credit_paper":
        expected_headers = ["Metric", "Base case", "Threshold / interpretation", "Comment"]
        labels = (
            "Requested senior debt", "Gross screening debt ceiling",
            "Headroom / shortfall", "Binding constraint",
        )
    else:
        return None
    if headers != expected_headers or not isinstance(rows, list):
        return None
    selected = []
    for label in labels:
        matches = [row for row in rows if isinstance(row, list) and row and row[0] == label]
        if len(matches) != 1:
            continue
        row = matches[0]
        if len(row) == len(headers) and all(isinstance(cell, str) and len(cell) <= 1500 for cell in row):
            selected.append(row)
    if not selected:
        return None
    currency_section = content.get(
        "financial_performance" if report_type == "valuation_advisory" else "financial_performance_forecast"
    )
    nzd_basis = isinstance(currency_section, dict) and NZD_REPORTING_NOTE in str(
        currency_section.get("narrative") or ""
    )
    return {"headers": headers, "rows": selected, "currency": "NZD" if nzd_basis else None}
