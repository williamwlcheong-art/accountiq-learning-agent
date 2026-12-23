"""Compare public browser cash allocations with the server across all presets.

Run with the project Python environment and Node after installing web dependencies.
No server, account or external service is used.
"""
from __future__ import annotations

import json
import subprocess
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from monthly_cash_timing import calculate_monthly_cash_timing
from public_sample_scenario import PublicSampleChoices, build_public_sample_scenario, public_sample_timing_schedule


def main():
    schedules = {timing: public_sample_timing_schedule(timing)[0] for timing in ("even", "early")}
    cases = []
    for growth, margin, investment in product(
        ("slower", "steady", "faster"), ("lower", "current", "higher"),
        ("lower", "standard", "higher"),
    ):
        sample = build_public_sample_scenario(PublicSampleChoices(
            growth=growth, margin=margin, investment=investment,
        ))
        for case_name, case in sample["scenarios"].items():
            for projection in case["cash_flow"]:
                for timing, schedule in schedules.items():
                    expected = calculate_monthly_cash_timing([projection], [schedule])[0]
                    cases.append({
                        "name": f"{growth}/{margin}/{investment}/{case_name}/Y{projection['year']}/{timing}",
                        "projection": projection, "schedule": schedule, "timing": timing, "expected": expected,
                    })
                    # Introduce offsetting financing movements with different timing.
                    net = projection["cash_flow_from_financing"]
                    detailed = {
                        **projection, "new_borrowing": max(net, 0) + 1000,
                        "principal_repayment": max(-net, 0) + 1000,
                        "owner_capital_contributions": 0, "interest": 0, "owner_distributions": 0,
                    }
                    even, early = schedules["even"]["operations"], schedules["early"]["investing"]
                    financing = {
                        "new_borrowing": even, "owner_capital_contributions": even,
                        "interest": even, "principal_repayment": early, "owner_distributions": even,
                    }
                    cases.append({
                        "name": f"{growth}/{margin}/{investment}/{case_name}/Y{projection['year']}/{timing}/gross",
                        "projection": detailed, "schedule": schedule, "timing": timing, "financing": financing,
                        "expected": calculate_monthly_cash_timing([detailed], [schedule], [financing])[0],
                    })
    completed = subprocess.run(
        ["node", str(ROOT / "web" / "scripts" / "verify-cash-timing-parity.mjs")],
        input=json.dumps(cases), text=True, cwd=ROOT / "web", check=False,
    )
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
