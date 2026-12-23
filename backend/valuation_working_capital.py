"""Validate a documented forward operating working-capital assumption."""
from datetime import date
import math


def normalise_valuation_working_capital(value: object, valuation_date: object = None) -> dict | None:
    """Keep the forecast ratio separate from reported working-capital balances."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("Working-capital assumptions must be an object.")
    if set(value) - {"ratio_pct", "source", "as_of", "confirmed"}:
        raise ValueError("Unrecognised working-capital assumptions were supplied.")
    raw = value.get("ratio_pct")
    if isinstance(raw, bool) or raw in (None, ""):
        raise ValueError("Enter forecast operating working capital as a percentage of revenue.")
    try:
        ratio = float(raw)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Enter forecast operating working capital as a percentage of revenue.") from None
    if not math.isfinite(ratio) or not -100 <= ratio <= 100:
        raise ValueError("Forecast operating working capital must be between -100% and 100% of revenue.")
    if round(ratio, 2) != ratio:
        raise ValueError("Enter the working-capital percentage to no more than two decimal places.")
    source = value.get("source")
    if not isinstance(source, str) or not 12 <= len(source.strip()) <= 600:
        raise ValueError("Describe the working-capital evidence in 12–600 characters.")
    if value.get("confirmed") is not True:
        raise ValueError("Confirm the ratio excludes cash and interest-bearing debt.")
    try:
        as_of = date.fromisoformat(str(value.get("as_of") or ""))
        effective_date = date.fromisoformat(str(valuation_date)) if valuation_date else date.today()
    except ValueError:
        raise ValueError("Enter a valid working-capital source date and valuation date in YYYY-MM-DD format.") from None
    if as_of > effective_date:
        raise ValueError("The working-capital source date cannot be after the valuation date.")
    return {"ratio_pct": ratio, "source": source.strip(), "as_of": as_of.isoformat(), "confirmed": True}
