"""Illustrative monthly allocation of annual scenario cash flows."""
from decimal import Decimal, ROUND_HALF_UP, localcontext
from calendar import monthrange
from datetime import date

ACTIVITIES = ("operations", "investing", "financing")
FLOW_FIELDS = ("cash_flow_from_operations", "cash_flow_from_investing", "cash_flow_from_financing")
FINANCING_COMPONENTS = {
    "new_borrowing": 1, "owner_capital_contributions": 1, "interest": -1,
    "principal_repayment": -1, "owner_distributions": -1,
}
MAX_CENTS = 9007199254740991


def fiscal_month_labels(source_end: date | None, forecast_year: int) -> list[str] | None:
    """Label monthly buckets only when the source closes at a calendar month end."""
    if source_end is None or source_end.day != monthrange(source_end.year, source_end.month)[1]:
        return None
    start = source_end.year * 12 + source_end.month - 1 + (forecast_year - 1) * 12 + 1
    labels = []
    for offset in range(12):
        year, month = divmod(start + offset, 12)
        if not 1 <= year <= 9999:
            return None
        labels.append(date(year, month + 1, 1).strftime("%B %Y"))
    return labels


def _normalise_allocations(value, keys, label):
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError(f"{label} must contain exactly three forecast years.")
    clean = []
    for year in value:
        if not isinstance(year, dict) or set(year) != set(keys):
            raise ValueError(f"{label} requires every supported allocation.")
        entry = {}
        for key in keys:
            points = year[key]
            if (not isinstance(points, list) or len(points) != 12
                    or any(type(point) is not int or not 0 <= point <= 10000 for point in points)
                    or sum(points) != 10000):
                raise ValueError("Each activity requires 12 integer basis-point allocations totalling 100%.")
            entry[key] = list(points)
        clean.append(entry)
    return clean


def normalise_monthly_cash_timing(value):
    return _normalise_allocations(value, ACTIVITIES, "Monthly cash timing")


def normalise_monthly_financing_timing(value):
    return _normalise_allocations(value, FINANCING_COMPONENTS, "Monthly financing timing")


def _cents(value):
    number = Decimal(str(value))
    if not number.is_finite() or abs(number) > Decimal(MAX_CENTS) / 100:
        raise ValueError("Numeric range")
    return int((number * 100).to_integral_value(rounding=ROUND_HALF_UP))


def calculate_monthly_cash_timing(projections, schedule, financing_schedule=None):
    results = []
    with localcontext() as context:
        context.prec = 50
        for year_index, (projection, weights) in enumerate(zip(projections, schedule)):
            try:
                opening = _cents(projection["opening_cash"])
                closing = _cents(projection["closing_cash"])
                flows = [_cents(projection[key]) for key in FLOW_FIELDS]
                adjustment = closing - opening - sum(flows)
                if abs(adjustment) > 2:
                    raise ValueError("Annual cash movements do not reconcile.")
                components = None
                if financing_schedule is not None:
                    components = {}
                    for key, sign in FINANCING_COMPONENTS.items():
                        amount = _cents(projection[key]) * sign
                        if amount * sign < 0:
                            raise ValueError("Financing components must be non-negative.")
                        cumulative = previous = 0
                        values = []
                        for point in financing_schedule[year_index][key]:
                            cumulative += point
                            allocated = ((abs(amount) * cumulative + 5000) // 10000) * (-1 if amount < 0 else 1)
                            values.append(allocated - previous)
                            previous = allocated
                        components[key] = values
                    financing_difference = flows[2] - sum(sum(values) for values in components.values())
                    if abs(financing_difference) > 3:
                        raise ValueError("Annual financing components do not reconcile.")
                    adjustment += financing_difference
                allocations = []
                for amount, activity in zip(flows, ACTIVITIES):
                    cumulative = previous = 0
                    values = []
                    for point in weights[activity]:
                        cumulative += point
                        allocated = ((abs(amount) * cumulative + 5000) // 10000) * (-1 if amount < 0 else 1)
                        values.append(allocated - previous)
                        previous = allocated
                    allocations.append(values)
                months = []
                closing_cents = []
                balance = opening
                for index in range(12):
                    start = balance
                    movements = [values[index] for values in allocations]
                    if components is not None:
                        movements[2] = sum(values[index] for values in components.values())
                    rounding = adjustment if index == 11 else 0
                    balance += sum(movements) + rounding
                    if any(abs(value) > MAX_CENTS for value in [start, balance, *movements]):
                        raise ValueError("Numeric range")
                    closing_cents.append(balance)
                    months.append({
                        "month": index + 1, "opening": start / 100,
                        **{key: amount / 100 for key, amount in zip(ACTIVITIES, movements)},
                        **({"financing_components": {key: values[index] / 100 for key, values in components.items()}}
                           if components is not None else {}),
                        "rounding": rounding / 100, "closing": balance / 100,
                    })
                lowest_index = min(range(12), key=closing_cents.__getitem__)
                lowest = months[lowest_index]
                first = next((index + 1 for index, balance in enumerate(closing_cents) if balance < 0), None)
                results.append({"year": projection["year"], "status": "available", "months": months,
                                "lowest_month": lowest["month"], "lowest_cash": lowest["closing"],
                                "cash_needed_to_avoid_shortfall": max(0, -closing_cents[lowest_index]) / 100,
                                "first_shortfall_month": first, "rounding_adjustment": adjustment / 100})
            except (ValueError, ArithmeticError):
                results.append({"year": projection["year"], "status": "unavailable",
                                "reason": "Annual cash movements do not reconcile or exceed the supported numeric range."})
    return results


def summarize_monthly_cash_timing(timings):
    """Summarise the lowest month-end balance across the complete forecast."""
    if len(timings) != 3 or any(item.get("status") != "available" for item in timings):
        return {"status": "unavailable"}
    lowest = min(timings, key=lambda item: item["lowest_cash"])
    first = next((item for item in timings if item["first_shortfall_month"] is not None), None)
    return {
        "status": "available",
        "lowest_cash": lowest["lowest_cash"],
        "lowest_year": lowest["year"],
        "lowest_month": lowest["lowest_month"],
        "first_shortfall_year": first["year"] if first else None,
        "first_shortfall_month": first["first_shortfall_month"] if first else None,
        "cash_needed": lowest["cash_needed_to_avoid_shortfall"],
    }
