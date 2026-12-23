"""Versioned, deterministic follow-ups and evidence boundaries for report preparation.

The interview records management representations, not independently verified facts.
Missing information never becomes zero or a completed diligence item.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date
import math

VERSION = 1
CASH_BUDGET_DOWNSIDE_EBITDA_REDUCTION_PCT = 20.0
GROUPS = [
    ("business", "Confirm the business"),
    ("trading", "Explain recent trading"),
    ("risks", "People, customers and commitments"),
    ("report", "Support the report conclusion"),
]
FUNDING_FIELDS = [
    ("purchase", "Purchase, project or asset cost ($)", "transaction_value"),
    ("refinance", "Existing debt paid out at settlement ($)", "refinance_amount"),
    ("fees", "Transaction and finance fees ($)", "transaction_costs"),
    ("working_capital", "Initial working-capital buffer ($)", "working_capital_buffer"),
    ("equity", "Owner cash / equity contribution ($)", "equity_contribution"),
    ("other_funding", "Other funding, including any separate bridge ($)", "sponsor_bridge_amount"),
]


def question(key, group, label, help_text, use, *, kind="text", choices=None, seed=None, minimum=0):
    return dict(key=key, group=group, label=label, help=help_text, report_use=use,
                kind=kind, choices=choices or [], seed=seed, minimum=minimum)


def _choices(*pairs):
    return [dict(value=value, label=label) for value, label in pairs]


def _value(interview, key):
    item = interview.get("answers", {}).get(key, {})
    return item.get("value") if item.get("state") == "answered" else None


def supported_maintenance_capex(interview_value: dict | None) -> float | None:
    """Return the stated capex amount only when management also cites support."""
    interview = validate_interview(interview_value)
    amount_answer = interview["answers"].get("maintenance_capex", {})
    support_answer = interview["answers"].get("capex_support", {})
    support = support_answer.get("value")
    if amount_answer.get("state") != "answered" or support_answer.get("state") != "answered":
        return None
    if not isinstance(support, str) or not support.strip():
        return None
    return _maintenance_capex_amount(interview)


def _maintenance_capex_amount(interview: dict) -> float | None:
    amount_answer = interview["answers"].get("maintenance_capex", {})
    if amount_answer.get("state") != "answered" or isinstance(amount_answer.get("value"), bool):
        return None
    try:
        amount = float(amount_answer["value"])
    except (KeyError, TypeError, ValueError):
        return None
    if not math.isfinite(amount) or not 0 <= amount <= 1e12:
        return None
    return amount


def questions_for(report_type: str, base: dict, interview: dict | None = None) -> list[dict]:
    interview = interview or {}
    val = report_type == "valuation_advisory"
    qs = [
        question("entity_scope", "business", "Which business does this report cover?",
                 "Confirm the legal entity, trading name, owners and whether any related entities or assets are included. A short sentence is enough.",
                 "Defines the entity and ownership covered by the report.", seed=base.get("borrower_structure")),
        question("business_activity", "business", "What do customers pay this business for?",
                 "Be specific about what the business does, not only a broad label such as ‘services’. For example, say ‘collision and panel repair workshop’; include its main customers, location and any separate activity contributing materially to revenue.",
                 "Explains the business and supports industry selection; website claims remain separately attributed.", seed=base.get("operations_and_services")),
        question("trading_direction", "trading", "Since the latest accounts, how has trading changed?",
                 "Compare with the same period last year, rather than a full year against a part year.",
                 "Tests whether the historical accounts still describe the business.", kind="choice",
                 choices=_choices(("similar", "Broadly similar"), ("better", "Improved"), ("worse", "Weakened"), ("mixed", "Mixed or seasonal"))),
        question("current_trading_evidence", "trading", "What recent figures support that view?",
                 "Give the period covered, revenue and operating profit if available, and the management-accounts or budget filename/date. Do not annualise a seasonal part year. Choose ‘I don’t know yet’ if unavailable.",
                 "Provides a dated current-trading check; a document reference alone is not independent verification."),
    ]
    if _value(interview, "trading_direction") in {"better", "worse", "mixed"}:
        qs.append(question("trading_change", "trading", "What caused the change, and will it continue?",
                           "Explain the biggest one or two drivers, their approximate effect and when they began. For example: a lost contract, price change, extra staff or one-off work.",
                           "Connects financial trends to sustainable earnings and the downside case."))
    if not val:
        qs += [
            question("owner_dependency", "risks", "Could the business operate without its owner for a month?",
                     "Think about sales, technical work, approvals and customer relationships.", "Identifies management and continuity risk.", kind="choice",
                     choices=_choices(("independent", "Yes, the team can run it"), ("shared", "Mostly, with some support"), ("critical", "No, it relies on the owner"))),
            question("customer_concentration", "risks", "How much revenue comes from the largest customer or referral source?",
                     "Include an insurer, franchise or platform if it controls customer referrals.", "Identifies revenue concentration and retention risk.", kind="choice",
                     choices=_choices(("under_10", "Less than 10%"), ("10_to_25", "10–25%"), ("over_25", "More than 25%"), ("consumer_or_diversified", "Many small customers"))),
        ]
    dependency = base.get("owner_dependency") if val else _value(interview, "owner_dependency")
    concentration = base.get("customer_concentration") if val else _value(interview, "customer_concentration")
    if dependency not in {"independent", None, ""}:
        qs.append(question("owner_continuity", "risks", "Who would take over the owner's work?",
                           "List the key duties, available cover, handover time and likely replacement cost. State how much owner pay is already in the accounts so costs are not counted twice.",
                           "Supports continuity analysis and review of replacement-manager normalisation.", seed=base.get("management_continuity")))
    if concentration in {"10_to_25", "over_25", "unknown"}:
        qs.append(question("customer_contracts", "risks", "What protects the main customer or referral relationships?",
                           "Use customer A/B if names are sensitive. Give approximate revenue share, contract expiry or notice period, any change-of-owner clause and how lost work could be replaced.",
                           "Supports a specific concentration-risk assessment and mitigation."))
    qs += [
        question("premises_basis", "risks", "How are the premises occupied?",
                 "Include a property owned by a related person as well as a normal lease.", "Identifies lease, rent and operating-location exposure.", kind="choice",
                 choices=_choices(("leased", "Leased"), ("related", "Owned by an owner or related entity"), ("owned", "Owned by this business"), ("none", "No dedicated premises"))),
        question("material_risks", "risks", "Is anything else likely to affect earnings or repayments?",
                 "Consider a key supplier, staff shortage, licence, dispute, tax arrears, insurance gap, guarantee or major equipment replacement.",
                 "Records material risks and contingent commitments.", kind="choice",
                 choices=_choices(("none_known", "None that I am aware of"), ("yes", "Yes, there is something to explain"))),
    ]
    if _value(interview, "premises_basis") in {"leased", "related"}:
        qs.append(question("premises_terms", "risks", "What are the important premises terms?",
                           "Give annual rent, lease expiry, renewals, landlord relationship and consent needed for a sale. Reference the lease or state which terms are unconfirmed.",
                           "Supports rent normalisation, continuity and lender security review.", seed=base.get("premises_and_lease")))
    if _value(interview, "material_risks") == "yes":
        qs.append(question("risk_response", "risks", "What could happen, and what is being done about it?",
                           "For each material issue, give the amount or business impact, timing, action and the person responsible. Separate an agreed solution from a proposed one.",
                           "Turns a generic risk list into an evidence-based action plan."))
    if val:
        qs += [
            question("valuation_date", "report", "At what date should the business be valued?",
                     "Use the date relevant to the intended decision. Historical valuations need evidence available at that date.",
                     "Sets the valuation date and the effective-date check for the beta source.", kind="date", seed=base.get("valuation_date")),
            question("valuation_interest", "report", "Which interest needs to be valued?",
                     "The standard model values the whole operating business and bridges to 100% equity. A partial interest or special rights need separate adviser analysis.",
                     "Prevents a whole-business result being mistaken for a minority-interest valuation.", kind="choice",
                     choices=_choices(("whole", "Whole business / 100% equity"), ("partial", "Partial interest or special rights"))),
            question("valuation_scope", "report", "Who will use the valuation, and what is included?",
                     "Identify the intended reader and decision, any excluded property or assets and any special transaction terms.",
                     "Defines the scope and intended use of the report."),
            question("forecast_support", "report", "What supports the next 12–24 months of earnings?",
                     "Explain expected volumes, prices, margins and capacity. Separate signed work from a sales opportunity, and reference a dated budget or contracts. Say what would cause a downside.",
                     "Supports the forecast narrative and review of the growth assumption.", seed=base.get("forecast_pipeline_evidence")),
            question("maintenance_capex", "report", "What annual equipment replacement spending keeps the business operating?",
                     "Enter a typical annual amount in dollars, excluding expansion spending. Zero means no replacement spending, not unknown. Use ‘I don’t know yet’ if you need your accountant.",
                     "Replaces the depreciation proxy for maintenance capital expenditure when supported.", kind="money"),
            question("capex_support", "report", "What supports the equipment-spending estimate?",
                     "Reference the asset register, replacement plan or recent purchases. Mention any overdue replacement or expansion investment separately.",
                     "Explains the reinvestment assumption and any omitted growth investment."),
            question("balance_changes", "report", "Have cash, debt or non-operating assets changed since the accounts?",
                     "Give current balances with dates, or confirm the accounts are still representative. Include shareholder loans, equipment finance and cash needed to run the business. Use the earnings-review controls to change figures; this note alone does not change the equity bridge.",
                     "Checks whether the enterprise-to-equity bridge needs updating."),
        ]
    else:
        qs += [
            question("funding_plan", "report", "How will the total funding requirement be met?",
                     "Break down the purchase or project cost, fees, refinance payouts and working-capital buffer; then the requested facility, owner cash and other funding. Explain any shortfall or timing gap.",
                     "Checks sources and uses and whether the request fully funds the transaction."),
            question("funding_breakdown", "report", "Confirm the funding amounts",
                     "Enter dollars for each item, including zero where it does not apply. The proposed main facility is already captured. Do not count the same cost or funding twice; explain whether each funding source is committed in the answer above.",
                     "Reconciles total uses against the facility, owner cash and other funding.", kind="funding"),
            question("debt_position", "report", "What happens to the business's existing debts?",
                     "Include overdrafts, equipment finance, leases treated as debt, shareholder loans and tax arrangements. The next step records each debt once.",
                     "Determines retained and refinanced debt and total repayment obligations.", kind="choice",
                     choices=_choices(("none", "There are no existing debts"), ("schedule", "There are debts to list"))),
            question("cash_budget_basis", "report", "Do you have a supported cash budget for the next 12 months?",
                     "Use a budget that includes cash tax, equipment spending, working-capital needs and owner distributions. Your accountant can supply these amounts.",
                     "Distinguishes a cash-flow assessment from an EBITDA-only screening calculation.", kind="choice",
                     choices=_choices(("available", "Yes, I can provide the amounts"), ("not_available", "Not yet — prepare a limited screening draft"))),
            question("security_evidence", "report", "What supports the proposed security?",
                     "Identify each asset, legal owner, value and valuation date/source, existing lender claims and guarantees. If unsecured, state that explicitly and explain any proposed guarantees.",
                     "Supports collateral assessment; book value is not automatically realisable security value.", seed=base.get("security_notes")),
            question("repayment_downside", "report", "How would repayments be met if trading fell or a major customer left?",
                     "Explain the likely effect, cash reserves or committed support, actions available and any balloon/refinance payment. Do not describe uncommitted funding as assured.",
                     "Supports the repayment rationale, downside case and conditions.", seed=base.get("source_of_repayment")),
        ]
        if _value(interview, "debt_position") == "schedule":
            qs.append(question("debt_schedule", "report", "List each existing debt and its repayments",
                               "Use current lender statements. Payments cover the same next 12 months as the cash budget. For a debt repaid at settlement, show its payout balance and select ‘Refinance at settlement’. Include any payments before settlement in the cash budget or explain the timing gap.",
                               "Calculates retained debt service and identifies refinance payouts.", kind="debts"))
        if _value(interview, "debt_position") in {"none", "schedule"}:
            qs.append(question("debt_reconciliation", "report", "How does this debt position reconcile to the accounts?",
                               "Give the statement date and explain new borrowing, repayments or unrecorded obligations since the accounts. Confirm that all business debt and guarantees have been considered.",
                               "Documents changes between historical borrowings and the current debt schedule."))
        if _value(interview, "cash_budget_basis") == "available":
            qs += [question("budget_start", "report", "When does this 12-month budget start?",
                            "Use the first day of the budget period. All repayments and cash amounts below must cover this same period.", "Aligns cash flow and debt service.", kind="date")]
            for key, label, help_text, minimum in [
                ("budget_ebitda", "Budget operating profit before interest, tax and depreciation ($)", "Use the next 12 months, after normal operating costs and owner salaries. Keep lease/rent treatment consistent with the debt schedule.", -1e12),
                ("cash_tax", "Cash tax payable in those 12 months ($)", "Include tax instalments and arrears payments; do not enter accounting tax expense unless it equals cash payable.", 0),
                ("cash_capex", "Equipment and other capital spending paid in those 12 months ($)", "Include maintenance and expansion cash spending. Do not also deduct it in EBITDA.", 0),
                ("cash_working_capital", "Extra cash tied up in stock, debtors and creditors ($)", "Positive uses cash; negative releases cash. Exclude borrowing and cash itself.", -1e12),
                ("cash_distributions", "Owner drawings, dividends and other cash commitments ($)", "Include cash outflows not already in EBITDA, tax or capex. Exclude salary already in operating costs.", 0),
                ("new_interest", "Interest and finance fees on all proposed facilities in those 12 months ($)", "Use the lender's schedule or a clearly labelled proposed schedule. Include ongoing fees and any additional bridge or other new borrowing.", 0),
                ("new_principal", "Principal repayments on all proposed facilities in those 12 months ($)", "Include any additional bridge and any balloon falling due in the period. Enter zero only if no principal is due.", 0),
            ]:
                qs.append(question(key, "report", label, help_text, "Used in the next-12-month cash-flow and all-debt repayment calculation.", kind="money", minimum=minimum))
            qs.append(question("budget_source", "report", "Where did the budget and repayment figures come from?",
                               "Name the preparer, date, budget and lender-schedule references. Explain assumptions, treatment of leases and any refinance timing gap. These remain management-supplied until reviewed.",
                               "Retains the basis of the cash-flow and repayment calculation."))
        for q in qs:
            if q["kind"] == "funding":
                q["fields"] = [dict(key=k, label=label, seed=base.get(legacy)) for k, label, legacy in FUNDING_FIELDS]
            elif q["key"] in {"debt_position", "debt_schedule", "debt_reconciliation"}:
                q["group"] = "debts"
            elif q["key"] in {"cash_budget_basis", "budget_start", "budget_source", "budget_ebitda", "cash_tax", "cash_capex", "cash_working_capital", "cash_distributions", "new_interest", "new_principal"}:
                q["group"] = "cash"
    return qs


def validate_interview(value: object) -> dict:
    if value is None:
        return {"version": VERSION, "answers": {}}
    if not isinstance(value, dict) or type(value.get("version")) is not int or value.get("version") != VERSION or not isinstance(value.get("answers"), dict):
        raise ValueError("Please refresh the additional questions; their saved format is invalid.")
    answers = value["answers"]
    if len(answers) > 60:
        raise ValueError("Too many interview answers were supplied.")
    clean = {}
    for key, entry in answers.items():
        if not isinstance(key, str) or len(key) > 60 or not isinstance(entry, dict) or entry.get("state") not in {"answered", "unknown"}:
            raise ValueError("An interview answer is invalid.")
        if entry["state"] == "unknown":
            clean[key] = {"state": "unknown"}
            continue
        answer = entry.get("value")
        if key == "funding_breakdown":
            if not isinstance(answer, dict) or set(answer) != {k for k, _, _ in FUNDING_FIELDS}:
                raise ValueError("Provide all six funding amounts, including zero where an item does not apply, or mark the funding breakdown unknown.")
            funding = {}
            for k, label, _ in FUNDING_FIELDS:
                try:
                    raw = answer[k]
                    if isinstance(raw, bool) or raw in (None, ""):
                        raise ValueError()
                    n = float(raw)
                    if not math.isfinite(n) or not 0 <= n <= 1e12:
                        raise ValueError()
                    funding[k] = n
                except (TypeError, ValueError):
                    raise ValueError(f"Provide a finite, non-negative amount for {label}, including zero if known.")
            answer = funding
        elif key == "debt_schedule":
            if not isinstance(answer, list) or len(answer) > 30:
                raise ValueError("List up to 30 existing debts.")
            debts = []
            for row in answer:
                if not isinstance(row, dict):
                    raise ValueError("Each debt needs its own row.")
                name = str(row.get("name") or "").strip()
                if not name or len(name) > 160 or row.get("treatment") not in {"retain", "refinance"}:
                    raise ValueError("Each debt needs a lender/facility name and retained/refinanced choice.")
                clean_row = {"name": name, "treatment": row["treatment"]}
                for field in ("balance", "interest", "principal"):
                    raw = row.get(field)
                    if isinstance(raw, bool) or raw in (None, ""):
                        raise ValueError(f"{name}: provide {field}, including zero when known.")
                    try:
                        number = float(raw)
                    except (ValueError, TypeError):
                        raise ValueError(f"{name}: {field} must be a number.")
                    if not math.isfinite(number) or not 0 <= number <= 1e12:
                        raise ValueError(f"{name}: {field} must be a finite, non-negative amount.")
                    clean_row[field] = number
                if clean_row["principal"] > clean_row["balance"]:
                    raise ValueError(f"{name}: principal repayments exceed the current balance; explain future draws separately.")
                if clean_row["treatment"] == "refinance" and (clean_row["interest"] or clean_row["principal"]):
                    raise ValueError(f"{name}: a debt refinanced at settlement must have zero retained payments; explain pre-settlement payments separately.")
                debts.append(clean_row)
            answer = debts
        elif isinstance(answer, bool) or not isinstance(answer, (str, int, float)):
            raise ValueError("Interview answers must be text or a finite amount.")
        elif isinstance(answer, (int, float)) and not math.isfinite(answer):
            raise ValueError("Interview amounts must be finite.")
        elif isinstance(answer, str):
            answer = answer.strip()
            if len(answer) > 2000:
                raise ValueError("Keep each answer under 2,000 characters.")
        clean[key] = {"state": "answered", "value": answer}
    return {"version": VERSION, "answers": clean}


def review_interview(
    report_type: str,
    base: dict,
    financial_rows: list[dict] | None = None,
    confirmed_annual_pnl_periods: object = None,
) -> dict:
    interview = validate_interview(base.get("interview"))
    questions = questions_for(report_type, base, interview)
    gaps, unanswered, blocking_gaps = [], [], []
    for q in questions:
        entry = interview["answers"].get(q["key"], {})
        value = _value(interview, q["key"])
        # The first-pass valuation intake already asks for this date. Carry it
        # into the adaptive interview record so the report does not call an
        # explicitly supplied valuation date unconfirmed. An explicit
        # "I don't know yet" in the interview still takes precedence.
        if (
            q["key"] == "valuation_date"
            and value is None
            and entry.get("state") != "unknown"
        ):
            value = base.get("valuation_date")
        supplied = value is not None and value != "" and value != []
        if supplied and q["kind"] == "choice" and value not in {c["value"] for c in q["choices"]}:
            raise ValueError(f"Choose an available answer for: {q['label']}")
        if supplied and q["kind"] == "money":
            try:
                number = float(value)
            except (ValueError, TypeError):
                raise ValueError(f"Enter an amount for: {q['label']}")
            if not math.isfinite(number) or not q["minimum"] <= number <= 1e12:
                raise ValueError(f"Check the amount for: {q['label']}")
        if supplied and q["kind"] == "date":
            try:
                date.fromisoformat(str(value))
            except ValueError:
                raise ValueError("Use a valid budget start date (YYYY-MM-DD).")
        q["state"] = "answered" if supplied else "unknown" if entry.get("state") == "unknown" else "unanswered"
        q["value"] = value
        if q["state"] != "answered":
            gaps.append({"key": q["key"], "label": q["label"], "action": q["help"], "impact": q["report_use"]})
        if q["state"] == "unanswered":
            unanswered.append(q["key"])
    if report_type == "bank_credit_paper" and _value(interview, "cash_budget_basis") == "not_available":
        gaps.append({"key": "cash_budget", "label": "A supported 12-month cash budget is missing", "action": "Obtain a cash budget and all-debt repayment schedule.", "impact": "The report remains an EBITDA-based screening paper."})
    if report_type == "valuation_advisory":
        if financial_rows:
            from valuation import assess_valuation_financial_readiness

            readiness = assess_valuation_financial_readiness(
                financial_rows, confirmed_annual_pnl_periods
            )
            if readiness.get("requires_maintenance_capex_confirmation"):
                for question_row in questions:
                    if question_row["key"] == "maintenance_capex":
                        question_row["label"] = "What supported annual replacement spending keeps the business operating?"
                        question_row["help"] += (
                            " Required for this DCF because depreciation and amortisation were not reported for the selected base period. "
                            "A $0 estimate also needs a supporting reference."
                        )
                    if question_row["key"] == "capex_support":
                        question_row["help"] += " This reference is required before the DCF can be calculated."
            if readiness.get("requires_maintenance_capex_confirmation") and supported_maintenance_capex(base.get("interview")) is None:
                gap = {
                    "key": "supported_maintenance_capex",
                    "question_key": "maintenance_capex" if _maintenance_capex_amount(interview) is None else "capex_support",
                    "label": "A supported maintenance-capex estimate is required before the DCF can be calculated",
                    "action": (
                        "Enter the typical annual cost of replacing equipment needed to keep the business operating "
                        "and cite a source such as the asset register or replacement plan. Enter $0 only if that zero is supported."
                    ),
                    "impact": (
                        f"No depreciation or amortisation was reported for {readiness['valuation_base_period']}. "
                        "Without supported replacement spending, the DCF would incorrectly treat reinvestment as zero."
                    ),
                }
                gaps.append(gap)
                blocking_gaps.append(gap)
        if _value(interview, "valuation_interest") == "partial":
            gaps.append({"key": "partial_interest", "label": "Partial-interest or special-rights analysis is required", "action": "Have an adviser assess the interest and rights; do not pro-rate the whole-business valuation.", "impact": "The model's whole-business and 100% equity values do not conclude the requested partial-interest value."})
        for key in ("owner_dependency", "customer_concentration", "revenue_quality", "revenue_outlook"):
            if base.get(key) in {None, "", "unknown", "not_sure"}:
                gaps.append({"key": "initial_" + key, "label": {"owner_dependency": "Owner dependence needs confirmation", "customer_concentration": "Customer concentration needs confirmation", "revenue_quality": "Revenue quality needs confirmation", "revenue_outlook": "Revenue outlook needs confirmation"}[key], "action": "Review the initial business answers and their supporting evidence.", "impact": "The initial answer remains uncertain; a fuller narrative does not independently resolve it."})
    facts = []
    if report_type == "bank_credit_paper":
        funding = _value(interview, "funding_breakdown")
        if funding:
            uses = sum(funding[k] for k in ("purchase", "refinance", "fees", "working_capital"))
            sources = float(base.get("amount_requested") or 0) + funding["equity"] + funding["other_funding"]
            if abs(sources - uses) > 1:
                gaps.append({"key": "funding_difference", "label": f"Funding sources and uses differ by ${abs(sources - uses):,.0f}", "action": "Reconcile the purchase/project, payouts, fees, buffer and funding amounts.", "impact": "The transaction funding is not balanced."})
            if _value(interview, "debt_position") == "schedule" and _value(interview, "debt_schedule"):
                payout = sum(d["balance"] for d in _value(interview, "debt_schedule") if d["treatment"] == "refinance")
                if abs(funding["refinance"] - payout) > 1:
                    gaps.append({"key": "payout_difference", "label": "Refinance funding differs from the listed debt payouts", "action": "Reconcile lender payout balances with the funding breakdown.", "impact": "Refinance debts cannot be assumed repaid without adequate payout funding."})
    rows = financial_rows or []
    for label, keys in [("Revenue", ("revenue",)), ("Net profit", ("net_profit",)), ("Cash", ("cash_and_bank", "cash_and_equivalents", "cash")), ("Short-term debt", ("short_term_debt",)), ("Long-term debt", ("long_term_debt",)), ("Debt (maturity not stated)", ("debt_maturity_unspecified",))]:
        candidates = [r for r in rows if r.get("row_key") in keys and r.get("value") is not None]
        if candidates:
            row = max(candidates, key=lambda r: str(r.get("period", "")))
            facts.append(dict(label=label, period=row.get("period"), value=row["value"], source=row.get("filename") or "Uploaded accounts"))
    groups = GROUPS + ([("debts", "Existing debts"), ("cash", "Cash available for repayments")] if report_type == "bank_credit_paper" else [])
    return dict(version=VERSION, questions=questions, groups=[dict(key=k, label=v) for k, v in groups],
                gaps=gaps, unanswered=unanswered, facts=facts,
                blocking_gaps=blocking_gaps,
                status="needs_information" if gaps else "ready_for_review",
                answered_count=sum(q["state"] == "answered" for q in questions),
                responded_count=sum(q["state"] in {"answered", "unknown"} for q in questions),
                unknown_count=sum(q["state"] == "unknown" for q in questions),
                total_count=len(questions),
                review_note="Answers are management representations. Source checks, model assumptions and professional review remain necessary before reliance.")


def credit_cash_flow(base: dict) -> dict | None:
    """First-year all-debt cash coverage, only with an explicitly complete numeric set."""
    interview = validate_interview(base.get("interview"))
    if _value(interview, "cash_budget_basis") != "available":
        return None
    position = _value(interview, "debt_position")
    if position not in {"none", "schedule"}:
        return None
    debts = _value(interview, "debt_schedule") if position == "schedule" else []
    if position == "schedule" and not debts:
        return None
    keys = ["budget_ebitda", "cash_tax", "cash_capex", "cash_working_capital", "cash_distributions", "new_interest", "new_principal"]
    values = {k: _value(interview, k) for k in keys}
    if any(v in (None, "") for v in values.values()) or not _value(interview, "budget_start") or not _value(interview, "budget_source") or not _value(interview, "debt_reconciliation"):
        return None
    # Validate choices, finite amounts and date even for direct model calls.
    review_interview("bank_credit_paper", base)
    n = {k: float(v) for k, v in values.items()}
    retained = [d for d in debts if d["treatment"] == "retain"]
    interest = n["new_interest"] + sum(d["interest"] for d in retained)
    principal = n["new_principal"] + sum(d["principal"] for d in retained)
    cash = n["budget_ebitda"] - n["cash_tax"] - n["cash_capex"] - n["cash_working_capital"] - n["cash_distributions"]
    service = interest + principal
    return dict(**n, budget_start=_value(interview, "budget_start"), budget_source=_value(interview, "budget_source"),
                cash_available=cash, interest=interest, principal=principal, debt_service=service,
                cash_dscr=cash / service if service > 0 else None, cash_surplus=cash - service,
                retained_debt=sum(d["balance"] for d in retained), refinance_payout=sum(d["balance"] for d in debts if d["treatment"] == "refinance"),
                downside_ebitda_reduction_pct=CASH_BUDGET_DOWNSIDE_EBITDA_REDUCTION_PCT,
                downside_cash_dscr=(
                    cash - abs(n["budget_ebitda"]) * CASH_BUDGET_DOWNSIDE_EBITDA_REDUCTION_PCT / 100
                ) / service if service > 0 else None)


def management_funding_table(base: dict) -> dict | None:
    """Build the separately attributed management funds-flow schedule, when supplied."""
    interview = validate_interview(base.get("interview"))
    funding = _value(interview, "funding_breakdown")
    if not isinstance(funding, dict):
        return None
    money = lambda value: f"${value:,.0f}"
    uses = sum(funding[key] for key in ("purchase", "refinance", "fees", "working_capital"))
    facility = float(base.get("amount_requested") or 0)
    sources = facility + funding["equity"] + funding["other_funding"]
    return {
        "headers": ["Uses", "Amount", "Sources", "Amount"],
        "rows": [
            ["Purchase / project / asset cost", money(funding["purchase"]), "Proposed main facility", money(facility)],
            ["Refinance payout", money(funding["refinance"]), "Owner cash / equity", money(funding["equity"])],
            ["Transaction / finance fees", money(funding["fees"]), "Other funding / bridge", money(funding["other_funding"])],
            ["Working-capital buffer", money(funding["working_capital"]), "", ""],
            ["Total uses", money(uses), "Total sources", money(sources)],
            ["Funding surplus / (shortfall)", money(sources - uses), "Reconciliation", "Balanced" if abs(sources - uses) <= 1 else "Needs review"],
        ],
    }


def attach_interview_to_report(content: dict, report_type: str, base: dict, financial_rows=None) -> None:
    """Deterministic report disclosure, including in evidence mode and provider output."""
    review = review_interview(
        report_type,
        base,
        financial_rows,
        base.get("_confirmed_annual_pnl_periods") if isinstance(base, dict) else None,
    )
    section = content.get("executive_summary", {})
    if not isinstance(section, dict):
        section = {"narrative": str(section)}
    content["executive_summary"] = section
    section["_information_review"] = {k: deepcopy(review[k]) for k in ("status", "gaps", "blocking_gaps", "answered_count", "total_count", "review_note")}
    label = "Preliminary draft — information outstanding" if review["gaps"] else "Management information captured — ready for adviser review"
    section["narrative"] = label + ". " + review["review_note"] + "\n\n" + str(section.get("narrative", ""))
    section["information_to_confirm"] = {"headers": ["Information needed", "Why it matters"], "rows": [[g["label"], g["impact"]] for g in review["gaps"]] or [["Management questions addressed", "Verify supporting sources and model assumptions before reliance."]]}
    target = "sensitivity_and_risks" if report_type == "valuation_advisory" else "key_risks_and_mitigants"
    part = content.get(target, {})
    if not isinstance(part, dict):
        part = {"narrative": str(part)}
    content[target] = part
    rows = []
    for q in review["questions"]:
        if q["kind"] == "debts":
            answer = "; ".join(f"{d['name']}: balance ${d['balance']:,.0f}; {d['treatment']}; 12-month interest ${d['interest']:,.0f}, principal ${d['principal']:,.0f}" for d in q["value"] or [])
        elif q["kind"] == "funding":
            answer = "; ".join(f"{label}: ${q['value'][k]:,.0f}" for k, label, _ in FUNDING_FIELDS) if q["value"] else ""
        elif q["kind"] == "choice":
            answer = next((c["label"] for c in q["choices"] if c["value"] == q["value"]), "")
        elif q["kind"] == "money" and q["state"] == "answered":
            answer = f"${float(q['value']):,.0f}"
        else:
            answer = str(q["value"] or "")
        rows.append([q["label"], answer if q["state"] == "answered" else "Not confirmed", q["report_use"]])
    part["management_evidence"] = {"headers": ["Question", "Management response (unverified)", "Use in this report"], "rows": rows}
    interview = validate_interview(base.get("interview"))
    # Preserve first-person evidence above; adapt its significance in the main narrative.
    trading = _value(interview, "trading_direction")
    detail = _value(interview, "trading_change") or _value(interview, "current_trading_evidence")
    if trading or detail:
        key = "financial_performance" if report_type == "valuation_advisory" else "financial_performance_forecast"
        section = content.get(key)
        if isinstance(section, dict):
            direction = {"similar": "broadly unchanged trading", "better": "improved trading", "worse": "weaker trading", "mixed": "mixed or seasonal trading"}.get(trading, "an unconfirmed trading direction")
            section["narrative"] = str(section.get("narrative", "")) + f"\n\nManagement reports {direction} since the historical accounts. " + (f"Its explanation is: {detail} " if detail else "Recent figures were not supplied. ") + "This commentary requires comparison with dated management accounts before relying on the historical earnings base."
    risk_notes = []
    for key, label in [("owner_continuity", "Continuity plan"), ("customer_contracts", "Customer retention"), ("premises_terms", "Premises commitments"), ("risk_response", "Other material exposures")]:
        value = _value(interview, key)
        if value and any(q["key"] == key for q in review["questions"]):
            risk_notes.append(f"{label}: management states {value}")
    if risk_notes:
        part["narrative"] = str(part.get("narrative", "")) + "\n\n" + "\n\n".join(risk_notes) + "\n\nThese are management representations; contract terms, costs and proposed mitigants require source review."
    if report_type == "bank_credit_paper":
        funding_table = management_funding_table(base)
        if funding_table:
            section = content.get("sources_and_uses", {})
            if not isinstance(section, dict):
                section = {"narrative": str(section)}
            section["narrative"] = (
                "Management-supplied funds flow. Funding amounts are proposed unless commitment evidence is reviewed. "
                + str(_value(interview, "funding_plan") or "The funding rationale remains unconfirmed.")
            )
            section["management_funds_flow_table"] = funding_table
            content["sources_and_uses"] = section
        cash = credit_cash_flow(base)
        if cash:
            ratio = lambda x: f"{x:.2f}x" if x is not None else "Not meaningful — no debt service supplied"
            coverage = content.get("coverage_and_sensitivity", {})
            if not isinstance(coverage, dict):
                coverage = {"narrative": str(coverage)}
            content["coverage_and_sensitivity"] = coverage
            coverage["all_debt_cash_coverage"] = {"headers": ["Next 12 months from " + cash["budget_start"], "Amount / ratio"], "rows": [
                ["Budget EBITDA", f"${cash['budget_ebitda']:,.0f}"], ["Cash tax", f"${cash['cash_tax']:,.0f}"],
                ["Capital spending", f"${cash['cash_capex']:,.0f}"], ["Working-capital cash use / (release)", f"${cash['cash_working_capital']:,.0f}"],
                ["Distributions / other commitments", f"${cash['cash_distributions']:,.0f}"], ["Cash available before debt service", f"${cash['cash_available']:,.0f}"],
                ["Retained and proposed debt interest / fees", f"${cash['interest']:,.0f}"], ["Retained and proposed debt principal", f"${cash['principal']:,.0f}"],
                ["All-debt cash DSCR", ratio(cash["cash_dscr"])], ["Cash surplus / (shortfall)", f"${cash['cash_surplus']:,.0f}"],
                [f"{cash['downside_ebitda_reduction_pct']:g}% EBITDA reduction, other cash uses unchanged", ratio(cash["downside_cash_dscr"])],
            ]}
            coverage["narrative"] = str(coverage.get("narrative", "")) + "\n\n" + (
                "Separate management-budget cash-flow assessment: the schedule below includes the proposed facility and all listed retained debts for the stated 12 months. "
                "It excludes debts identified as refinanced at settlement; payout funding and timing must be verified. It does not establish full-term coverage, lender acceptance or additional borrowing headroom. "
                f"The {cash['downside_ebitda_reduction_pct']:g}% EBITDA reduction is an illustrative stress, not a revenue forecast. Source stated by management: " + str(cash["budget_source"]))
            recommendation = content.get("recommendation", {})
            if isinstance(recommendation, dict):
                displayed_surplus = round(cash["cash_surplus"])
                if displayed_surplus < 0:
                    conclusion = (
                        "The supplied cash budget shows a repayment shortfall. The listed repayments are not covered; "
                        "revise the funding structure or cash plan and verify the evidence before a positive lending recommendation."
                    )
                elif displayed_surplus == 0:
                    conclusion = (
                        "The supplied cash budget shows no cash cushion after the listed repayments at whole-dollar "
                        "reporting precision. Verify the amounts and timing before a positive lending recommendation."
                    )
                else:
                    conclusion = (
                        "The supplied cash budget shows a surplus after the listed repayments; "
                        "source verification and lender assessment remain outstanding."
                    )
                recommendation["narrative"] = conclusion + (
                    "\n\n" + str(recommendation.get("narrative", ""))
                    if displayed_surplus > 0 else ""
                )
                content["executive_summary"]["narrative"] = conclusion + "\n\n" + content["executive_summary"]["narrative"]
