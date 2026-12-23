"""Validate optional, user-documented market-value financing assumptions."""
from datetime import date
import math


def normalise_valuation_financing(value: object, valuation_date: object = None) -> dict:
    """Return a model premise without inferring market values from book balances."""
    if value in (None, ""):
        return {"basis": "all_equity"}
    if not isinstance(value, dict):
        raise ValueError("Financing assumptions must be an object.")
    basis = value.get("basis", "all_equity")
    if basis == "all_equity":
        if any(v not in (None, "", False) for k, v in value.items() if k != "basis"):
            raise ValueError("Remove financing inputs when using the all-equity basis.")
        return {"basis": "all_equity"}
    if basis != "market_value_financed":
        raise ValueError("Choose the all-equity or market-value financing basis.")
    allowed = {"basis", "target_de_pct", "cost_of_debt_pct", "tax_pct", "source", "as_of", "confirmed"}
    if set(value) - allowed:
        raise ValueError("Unrecognised financing assumptions were supplied.")
    if value.get("confirmed") is not True:
        raise ValueError("Confirm that leverage uses target market values and the debt cost has been checked.")

    def percent(key: str, label: str, low: float, high: float, *, zero_allowed: bool = False) -> float:
        raw = value.get(key)
        if isinstance(raw, bool) or raw in (None, ""):
            raise ValueError(f"Enter {label} as a percentage.")
        try:
            number = float(raw)
        except (ValueError, TypeError, OverflowError):
            raise ValueError(f"Enter {label} as a percentage.") from None
        if not math.isfinite(number) or number < low or number > high or (number == low and not zero_allowed):
            raise ValueError(f"{label.capitalize()} must be {'at least' if zero_allowed else 'above'} {low:g}% and at most {high:g}%.")
        return number

    target = percent("target_de_pct", "target market-value debt / equity", 0, 1000)
    debt_cost = percent("cost_of_debt_pct", "pre-tax cost of debt", 0, 100)
    tax = percent("tax_pct", "tax rate", 0, 99, zero_allowed=True)
    source = value.get("source")
    if not isinstance(source, str) or not 12 <= len(source.strip()) <= 600:
        raise ValueError("Describe the source of the target market values, debt cost and tax assumption in 12–600 characters.")
    try:
        as_of = date.fromisoformat(str(value.get("as_of") or ""))
        effective_date = date.fromisoformat(str(valuation_date)) if valuation_date else date.today()
    except ValueError:
        raise ValueError("Enter a valid financing source date and valuation date in YYYY-MM-DD format.") from None
    if as_of > effective_date:
        raise ValueError("The financing source date cannot be after the valuation date.")
    return {"basis": basis, "target_de_pct": target, "cost_of_debt_pct": debt_cost,
            "tax_pct": tax, "source": source.strip(), "as_of": as_of.isoformat(),
            "confirmed": True}
