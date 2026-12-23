# Adaptive questions for usable valuation and credit drafts

The goal is a short guided interview that collects decision-relevant information and
shows its limits. AccountIQ should reuse the accounts and approved website, let users
confirm earlier answers, and ask follow-ups only where the answer creates a material
issue. A longer answer is useful when it explains an amount, date, cause, consequence,
supporting source or mitigation. Extra prose alone does not make a report credible.

## Journey

1. **Confirm the business.** Confirm legal scope and activities. Show extracted financial
   figures and neutral website facts with their sources. A user can confirm the website
   description or correct it; it does not establish private contracts or performance.
2. **Explain recent trading.** Compare like periods and describe the evidence. Improved,
   weaker or seasonal trading triggers a question about causes and persistence.
3. **People, customers and commitments.** Owner dependence triggers a cover/handover
   question; concentration triggers contract/renewal/replacement questions. Leased or
   related-party premises trigger lease terms; disclosed risks trigger impact and action.
4. **Support the report conclusion.** Valuation collects date, interest, scope, forecast
   support, reinvestment and balance changes. Credit collects the funding rationale,
   amounts, security evidence and downside repayment plan. Its debt and cash-budget
   branches are separate screens so users can work through them without one long form.
5. **Review the evidence.** Show answered questions, unknowns and specific missing items.
   Allow a preliminary draft with gaps, or a draft for adviser review when the management
   questions are addressed. Neither status is automatic professional or lender approval.

The intake sets this expectation before the follow-up begins: the first answers establish
context, then a tailored interview checks facts the accounts and website cannot establish.
Its progress count includes both answered and explicitly unknown responses, while unknowns
remain information gaps in the report. This lets users see that they completed the step
without mistaking an unknown for a verified fact.

Every question offers “I don’t know yet”. It records a gap, never zero or a positive
assertion. Users can save, return, amend answers and prepare another report from the same
accounts. Earlier private answers are suggested for confirmation, not silently reused as
current facts. Changing a branch excludes irrelevant old responses from the report.
Users can also move through a section by marking its unanswered or incomplete items
unknown in one action; complete answers remain intact, and unfinished funding/debt lists
are not converted into partial calculations.

## Examples of useful follow-ups

| Initial answer | Follow-up | Report consequence |
| --- | --- | --- |
| Trading weakened | What changed, when, by how much, and will it continue? | Explains whether historical earnings remain representative |
| One customer or referral source exceeds 25% | Revenue share, expiry, notice/change-of-control terms and replacement work | Specific concentration risk and supported mitigation |
| Owner is essential | Duties, available cover, handover and replacement cost; pay already in accounts | Continuity assessment and normalisation review without silently double counting salary |
| Premises are leased or related-party owned | Rent, expiry, renewals, landlord relationship and assignment consent | Operating continuity and rent review |
| Existing debt is being refinanced | Each balance, retain/refinance choice, retained interest/principal and source date | Reconciles retained obligations and settlement payouts |
| A cash budget is available | Same-period EBITDA, cash tax, all capex, working-capital use/release, distributions and all new repayments | Calculates next-12-month cash coverage alongside the historical EBITDA screen |

## Calculation and reporting rules

- Valuation retains the approved Damodaran total-unlevered-beta method. The interview's
  activity description helps classification; a partial-interest request remains a gap
  requiring adviser analysis rather than automatically pro-rating whole-business value.
- A stated valuation date controls the report basis and the beta effective-date check.
- A supplied annual maintenance-capex amount, including explicit zero, replaces the
  depreciation proxy only with a supplied supporting explanation. The source trail labels
  this management evidence; it does not claim the asset register was verified. Unknown
  capex retains the disclosed proxy and a gap.
- Narrative notes about changed cash/debt do not silently rewrite the equity bridge.
  Users must update the numeric controls; advisers must reconcile them to dated evidence.
- The credit funding breakdown totals purchase/project cost, refinance payouts, fees and
  initial working capital against the proposed facility, equity and other funding. A
  difference greater than one dollar or a mismatch with refinance payouts remains open.
- Cash available for debt service equals budget EBITDA less cash tax, cash capex,
  working-capital cash use and distributions/other commitments. A working-capital release
  adds cash. Debt service includes listed retained repayments and all proposed facilities.
- Debts refinanced at settlement are excluded from retained service, with payout funding
  and timing explicitly subject to verification. The user must align the budget period,
  lease treatment and all repayment amounts. This is a 12-month scenario, not full-term
  coverage or a contractual covenant certificate.
- Missing cash/debt inputs suppress the all-debt cash calculation. Zero service does not
  produce infinite coverage. A shortfall blocks a positive recommendation; a surplus
  that rounds to zero at whole-dollar reporting precision is described as no cash cushion.
  The 20% EBITDA stress is labelled illustrative.
- Detailed answers appear in a management-evidence schedule. Current-trading explanations,
  continuity plans, customer retention and commitments also inform the main narrative.
- The executive summary and completed-report screen distinguish outstanding information
  from management answers captured. Source verification and model/adviser review remain
  explicit. Public research never substantiates private customer contracts or debt terms.

## Implementation

`backend/adaptive_intake.py` owns versioned questions, conditions, validation, information
gaps, cash coverage and deterministic report disclosures. `/wizard/intake-review` obtains
owned source rows and can retrieve the approved public context. Source ownership and
financial conflicts are checked before displaying financial context.

`web/components/wizard/adaptive-interview.tsx` renders the server's questions, saves with
the existing private wizard draft and returns to the existing report-generation endpoint.
The server validates again on generation; the browser cannot assert its own readiness.
Historical API clients remain supported, but their missing interview evidence is disclosed.
The same report enrichment applies to evidence, demo and provider modes.

## Acceptance standard

Verify conditional questions, hidden-branch exclusion, unknown versus zero, numeric/date
validation, source ownership, saved answers after refresh, correction without re-upload,
mobile containment, exact cash/funding arithmetic and report/PDF propagation. Use a labelled
synthetic complete-answer case for private management facts that were not supplied by a
real client. Separately rerun the real uploaded accounts in evidence mode with private
unknowns preserved. Do not describe either case as independent client sign-off.

Live external AI-provider performance, independent first-time-user usability and the
truth of management representations require separate evidence. The application does not
become an automated auditor or a lender by collecting additional questions.

## Method references

Damodaran explains the need to examine private-business earnings and the owner's economic
contribution when estimating cash flow. This informs the normalisation and continuity
questions, alongside AccountIQ's existing private-beta skill:
[Private-company valuation discussion](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/CFTheory/deriv/ch30der.html).

ANZ New Zealand's business-plan and cash-flow templates support collecting recent
performance, business context and a dated cash budget. They inform this design, not a
claim that one bank's requirements represent all lenders:
[Business plan template](https://www.anz.co.nz/content/dam/anzconz/documents/business/business-plan-template.pdf),
[Cash-flow forecast template](https://www.anz.co.nz/content/dam/anzconz/documents/business/cash-flow-forecast-template.pdf).

## Verified outcome — 3 October 2026

The local app at `http://localhost:3000` now uses the updated production frontend and
evidence-mode backend. The implementation goal is verified within the following scope:

- Full backend suite: **725 passed, 1 skipped**. After the final evidence-summary rule
  correction, the affected rendering and quality suite passed **185 tests**, including
  one additional regression test. The existing security test skips when its unauthenticated
  upload hits the auth gate. Live external AI-provider generation was not exercised.
- Production-browser report journeys: **14 passed**, including full valuation capex and
  credit budget answers, conditional branches, refresh persistence, mobile containment,
  unknown answers, source conflicts and recovery. Fixture extraction and public research
  are explicitly simulated; uploaded fixtures now exercise real calculation and report
  assembly rather than returning a canned report.
- Frontend typecheck, lint and production build passed. Generated duplicate Next type
  files introduced by file synchronization were removed; no source files were removed.
- Real-account browser acceptance: **both reports passed** in evidence mode, with no
  route mocks. It reused the three previously ingested files, five financial years and
  18 reviewed classification lines. Report **13** is the 42-page valuation; report **14**
  is the 25-page credit paper. Website background, history, browser viewing and PDF
  downloads were checked. This was not a fresh OCR accuracy test.
- The real valuation retains total unlevered beta **2.882775046714589**, FY2025 revenue
  **$5,905,452** and EBITDA **$407,499**. Its financial, DCF and valuation summary tables
  match the previously verified private-beta output. Private questions remain unknown:
  **19 valuation gaps and 14 credit gaps** are disclosed, not silently filled in.
- A labelled synthetic credit case gives cash available of **$350,000**, retained plus
  proposed debt service of **$160,000**, DSCR **2.1875×**, and cash surplus **$190,000**.
  Its detailed narrative and PDF carry the supplied customer, trading and debt answers.
  The separate valuation case proves **$98,765** supported maintenance capex reaches
  the calculated report with its management-source qualification.
- Visual inspection covered executive summaries, information-gap schedules, management
  evidence tables, comparable evidence and the synthetic cash-coverage schedule. No
  clipping or table-text overlap was observed in those pages.

Acceptance also corrected two old quality rules that conflicted with honest limitations:
credit security evidence may legitimately remain “to be confirmed”, and the interview's
preliminary label is allowed alongside its information-gap schedule. Unfinished generated
content and artifact checks remain enforced. A misleading comparable-evidence summary
card was corrected: missing transactions can no longer be treated as market support
merely because the limitation text mentions EV/EBITDA.

Private artifacts and hashes are retained in
`output/verification/20261003-adaptive-intake/verification.json`; report PDFs and the
browser acceptance record are in its `real-accounts/` folder. These demonstrate working
outputs and clear next-information requirements. They do not establish independently
verified client facts, live external AI-provider reliability, first-time-user usability,
professional sign-off or lender acceptance.

## Revalidation — 15 October 2026

The adaptive valuation and credit journeys were rerun through the browser. The valuation
case carried a supported maintenance-capex answer into the calculation and disclosed
unanswered items. The credit case exercised conditional customer, debt, funding and cash
budget questions; it saved answers across refresh, stayed within a mobile viewport, and
carried reconciled sources and uses plus all-debt cash coverage into the report.

Verification: **744 backend tests passed, 1 skipped**; frontend typecheck and lint passed;
the complete development browser suite passed **31 tests**, and the standalone production
build/browser suite passed **31 tests**. This confirms the current regression and report
assembly paths. It is not an independent first-time-user study, and the existing real-account
reports still contain clearly disclosed unknowns that require client/adviser follow-up.
