# Synthetic report replay

From the project root, run the following command with a new output directory.

```bash
venv/bin/python scripts/verify_accounts_to_reports.py \
  --spec tests/fixtures/synthetic-report-replay.json \
  --output /private/tmp/accountiq-synthetic-replay-NEW
```

The fixture uses fictional statements, a reviewed fictional industry selection
and no public website. It checks 54 source-period values and their page,
period and currency, selected compiled tables in both reports, and the
valuation discount-rate and equity bridges. It also submits an optional
three-year scenario to both report routes, ties its opening amounts to the
reviewed source rows, and checks selected income, cash-flow and balance-sheet
cells in the compiled appendices. The scenario treats the fictional other
current liabilities as operating liabilities. This is a fixture assumption
that requires review for real accounts. The verifier checks that the appendix
headings survive HTML and PDF delivery. OCR requires the local extraction
dependencies.

For the fictional straight-line credit facility, the replay independently
recalculates interest, principal, four coverage cases, five amortisation
years and three screening limits from reviewed EBITDA and the intake terms.
The audit also supports interest-only, staged and fractional-term facilities.
Focused tests check those schedules and maturity balloons against the
generated credit tables. The audit requires positive EBITDA and a positive
funding rate. It does not establish lender approval.

The valuation audit also rebuilds the midpoint five-year FCFF schedule,
terminal reinvestment and enterprise value. It ties base revenue, unadjusted
EBITDA, depreciation and working capital to reviewed fictional source rows.
The maintenance-capex proxy equals depreciation in this fixture. The audit
uses the first displayed forecast revenue to estimate growth and allows for
rounding in the report cells. It does not verify a different growth policy or
management-supplied capex without an appropriate source basis.

The output contains extracted data, report content and a disposable database.
Use a new private directory for each run and remove the synthetic output
when it is no longer needed. The command does not send email or take payment.
