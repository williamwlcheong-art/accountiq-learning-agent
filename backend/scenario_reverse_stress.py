"""Find the first cash-reserve breach from a uniform EBITDA margin shock."""

from decimal import Decimal, ROUND_FLOOR

from financial_scenario import build_financial_cash_flow_scenario


def reverse_stress_cash_reserve(payload: object) -> dict:
    if not isinstance(payload, dict) or payload.get("minimum_cash_reserve") is None:
        raise ValueError("Enter a minimum cash reserve before running the reverse stress test.")
    # Validate the base case first. The optional downside case is independent
    # of this test and must not compound the margin shock.
    base_payload = {key: value for key, value in payload.items() if key != "downside_sensitivity"}
    baseline = build_financial_cash_flow_scenario(base_payload)
    reserve = baseline["cash_reserve"]["minimum_cash_reserve"]
    monthly = base_payload.get("monthly_cash_timing_schedule") is not None
    frequency = "month_end" if monthly else "year_end"

    def observations(result):
        if monthly:
            timings = result.get("monthly_cash_timing", [])
            if len(timings) != 3 or any(item.get("status") != "available" for item in timings):
                return None
            entries = [(month["closing"], item["year"], month["month"])
                       for item in timings for month in item["months"]]
        else:
            entries = [(row["closing_cash"], row["year"], None) for row in result["projections"]]
        return entries

    def lowest(result):
        entries = observations(result)
        return min(entries, key=lambda entry: entry[0]) if entries else None

    def response(status, observation, shock=None, maximum=None, first_breach=None):
        return {
            "status": status, "frequency": frequency, "currency": baseline["currency"],
            "minimum_cash_reserve": reserve, "margin_reduction_pp": shock,
            "maximum_tested_reduction_pp": maximum,
            "lowest_cash": observation[0] if observation else None,
            "lowest_year": observation[1] if observation else None,
            "lowest_month": observation[2] if observation else None,
            "first_breach_year": first_breach[1] if first_breach else None,
            "first_breach_month": first_breach[2] if first_breach else None,
        }

    def first_breach(result):
        return next((entry for entry in observations(result) or [] if entry[0] < reserve), None)

    observation = lowest(baseline)
    if observation is None:
        return response("unavailable", None)
    if observation[0] < reserve:
        return response("baseline_below_reserve", observation, 0, first_breach=first_breach(baseline))

    schedule = base_payload.get("operating_schedule")
    margins = ([float(row["ebitda_margin_pct"]) for row in schedule] if schedule is not None
               else [float(base_payload["assumptions"]["ebitda_margin_pct"])])
    # Search in whole basis points of margin. The model permits margins down
    # to -200%, so all years must remain inside its validated range.
    max_steps = int((Decimal(str(min(margins))) + Decimal(200)).scaleb(2)
                    .to_integral_value(rounding=ROUND_FLOOR))
    max_steps = max(0, min(40000, max_steps))

    def evaluate(steps, full=False):
        shock = steps / 100
        if schedule is None:
            changed = {**base_payload, "assumptions": {
                **base_payload["assumptions"], "ebitda_margin_pct": max(-200, margins[0] - shock)}}
        else:
            changed = {**base_payload, "operating_schedule": [
                {**row, "ebitda_margin_pct": max(-200, float(row["ebitda_margin_pct"]) - shock)}
                for row in schedule]}
        result = build_financial_cash_flow_scenario(changed)
        return result if full else lowest(result)

    end = evaluate(max_steps) if max_steps else observation
    if end is None:
        return response("unavailable", None, maximum=max_steps / 100)
    if end[0] >= reserve:
        return response("no_breach_in_range", end, maximum=max_steps / 100)
    # Cash is non-increasing as margin falls under the model's tax rules.
    low, high = 0, max_steps
    while high - low > 1:
        middle = (low + high) // 2
        candidate = evaluate(middle)
        if candidate is None:
            return response("unavailable", None, maximum=max_steps / 100)
        if candidate[0] < reserve:
            high = middle
        else:
            low = middle
    breached = evaluate(high, full=True)
    return response("breach_found", lowest(breached), high / 100, max_steps / 100, first_breach(breached))
