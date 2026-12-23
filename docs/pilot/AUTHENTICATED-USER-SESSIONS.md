# Authenticated owner and adviser workflow sessions

**Facilitator draft — no sessions have run and no participant feedback is represented here.**

Use the [local facilitator review](LOCAL-FACILITATOR-REVIEW.md) for anonymous
task observations and a combined summary.

This addendum extends the public-pages review in
[`FIRST-TIME-USER-SESSIONS.md`](FIRST-TIME-USER-SESSIONS.md) to the actual
AccountIQ workspace. Use it to test account setup, statement review, financial
modelling and draft-report status with independent owners and advisers. It is
not approval to accept customer data, validate a professional opinion or open
the service to public use.

## Required test environment

For a standalone preview, build and prepare a dedicated local output from
`web/` using the commands below.

```bash
ACCOUNTIQ_E2E_MODE=true ACCOUNTIQ_E2E_DIST_DIR=.next-release-local-review npm run build
ACCOUNTIQ_E2E_MODE=true ACCOUNTIQ_E2E_DIST_DIR=.next-release-local-review npm run prepare:standalone
```

From the project root, start it with the same output directory.

```bash
ACCOUNTIQ_USABILITY_STANDALONE=true ACCOUNTIQ_USABILITY_DIST_DIR=.next-release-local-review scripts/start-usability-sandbox.sh
```

The optional smoke test creates a disposable fictional account and checks the
sample download, OCR review and mobile layout. Run it in another terminal with
the printed loopback URL.

```bash
node scripts/verify_usability_preview.mjs http://127.0.0.1:3000
```

Add `--report` to generate a fictional valuation draft with the selected
forecast appendix and check its HTML and PDF. The smoke test also exercises
base/downside forecasts, Excel export and saved-scenario recovery.
Add `--credit` instead to test a fictional credit paper and its debt-scope
disclosure. Credit papers remain outside the private valuation pilot offer.
Add `--compare` to generate two valuation drafts from the same fictional
accounts and compare them in report history.
Add `--audit` to run automated WCAG A/AA checks on sampled screens.
For an optional local enquiry-draft check, set
`ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL` in the environment of both the
sandbox launcher and the smoke test, then add `--contact` to the test command.
The check inspects the homepage and pilot-page draft links without opening an
email application or sending mail. Keep the address out of source control.
Public contact approval remains disabled in the sandbox.

The smoke test does not represent independent participant acceptance.

Run only the local disposable E2E environment created by
[`start-usability-sandbox.sh`](../../scripts/start-usability-sandbox.sh).
The script binds the web app and API to `127.0.0.1`, creates a private
temporary database and file directory outside the project, disables email and
live AI credentials, uses the local extraction/OCR path, and removes the
temporary data when stopped with Ctrl-C. Registration and uploads are available
there only. Do not expose the server to the internet or another device, use the
local pilot database, add real service credentials, or run another E2E job
against its `.next-e2e` directory.

Before the participant arrives:

1. Stop any existing process on the selected local ports. Start the sandbox
   with `scripts/start-usability-sandbox.sh`. It stops before creating data if
   either port is occupied; choose alternate ports with
   `ACCOUNTIQ_USABILITY_FRONTEND_PORT` and `ACCOUNTIQ_USABILITY_BACKEND_PORT`
   if needed.
2. Confirm the browser URL's host is `127.0.0.1` (with its local port) and the
   login page loads. Keep the temporary-store path printed by the script only
   long enough to verify that cleanup removes it at the end.
3. Use a disposable account identity such as
   `owner-session@example.invalid` and a newly invented password. The sandbox
   has no mail delivery; do not enter a participant's real email or a reused
   password. Delete the account by stopping the sandbox after the session.
4. Use only
   [`synthetic-nz-financial-statements-scan.pdf`](../../tests/fixtures/synthetic-nz-financial-statements-scan.pdf).
   It is an image-only, fictional statement pack. Do not use the degraded-scan
   fixture unless a separate scan-quality task is planned.
5. Keep the session on the facilitator's computer. Do not expose the local
   service through a tunnel, public Wi-Fi share, proxy or port-forward.

If a participant offers real records or credentials, stop the task and ask
them not to share them. Do not save or upload them. If an external mail,
provider, payment or non-loopback request appears, stop both servers and
investigate before continuing.

## Session plan

Allow **55–70 minutes** after the public pages and report-sample session. Run
four individual sessions: two owners and two advisers. Use the neutral task
prompts below and the observation sheet in the main protocol. Do not guide the
participant to a control or explain financial terms before recording their
first interpretation.

### Tasks for every participant

1. **Create a test account and business**

   > Starting here, show me how you would set up a business workspace for this
   > fictional example. Tell me what you expect to happen at each step.

   Observe whether the person can tell that this is a local usability sandbox,
   find registration, enter disposable details and distinguish the business
   workspace from a report application.

2. **Upload and review the statement source**

   > Add the supplied fictional statement pack. Tell me what you would check
   > before accepting the extracted figures.

   Observe whether they can find upload, recognize the file is fictional,
   identify the reporting periods and units, open source pages, and understand
   a withheld or conflicting value. Record whether the source link and review
   language make the next step clear; do not score their accounting knowledge.

3. **Understand the financial picture**

   > Show me where you would look to understand this business's cash, debt and
   > short-term financial position. What would you want to verify?

   Observe whether the person can locate the balance-sheet and cash-flow
   analysis, distinguish reported inputs from ratios or model outputs, and
   identify missing or incompatible source information.

4. **Try the editable scenario**

   > Show me what you would change to see a weaker trading case. Explain what
   > changed in the forecast and what you would check before using it.

   Observe whether they can find the downside case, change an assumption, read
   forecast cash/debt and the selected balance-sheet check, and understand any
   tolerance or coverage-proxy limitation. Do not imply that the scenario is
   audited, lender-approved or a complete set of prospective statements.

5. **Find the report and its status**

   > If you wanted a valuation draft from this example, what would you do next?
   > What does the report status tell you about whether it can be relied on or
   > released?

   Observe whether the user understands source gaps, management inputs and
   assumptions; distinguishes a generated draft from operator-reviewed release;
   and can find the report viewer or an explanation of why a draft is paused.
   Do not ask for payment or treat an E2E generated example as a real valuation.

### Adviser follow-up

Give each adviser a second, empty fictional business in the same disposable
account. Do not duplicate or relabel one company's statement figures as another
company's records.

> Switch between these two fictional businesses. Show me where you would check
> which business, statements and report you are viewing, and what you would
> want to verify before discussing a draft with a client.

Observe whether the adviser can keep business context separate, return to the
right source documents, explain the report's evidence limits and identify what
must be agreed before any client record intake. No real client may be named or
described.

## Additional evaluation criteria

In addition to the main protocol rubric, record unaided/assisted/not-completed,
time, confidence (1–5) and severity (0–3) for:

| Area | Sufficient first-pass understanding | Material misunderstanding |
|---|---|---|
| Workspace | Knows which business is open and where its applications and files are | Believes a second business shares the first business's files or report |
| Source review | Can find the original page, period and unit and knows when a figure needs review | Treats an unreadable, conflicting or withheld value as verified |
| Analysis | Can distinguish source figures, ratios and model outputs | Treats a derived ratio or industry proxy as a reported fact |
| Scenario | Can explain which assumptions changed and sees balance/tolerance status | Treats the forecast as a complete, balanced plan or lender covenant result |
| Report status | Understands a generated draft is not professionally reviewed or released | Treats report generation as approval, professional sign-off or a lending decision |
| Information handling | Uses only the supplied fictional PDF and disposable account | Attempts to use real records, credentials or client details |

Any severity 3 issue is stop-ship for the affected workflow. Resolve critical
issues and repeat the changed task with fresh participants before inviting
real records. Keep notes anonymous and outside the repository; do not record
screen, audio, screenshots, names, contact details, business names or passwords.

## Close the session safely

1. Stop the sandbox with Ctrl-C.
2. Confirm both servers stop and the printed temporary-store directory no
   longer exists. Do not copy the database, PDFs or browser profile into the
   project, backup, shared drive or session notes.
3. Do not describe participants as customers, endorsers, reviewers or people
   who validated the valuation calculations.

These sessions test usability of a local synthetic workflow. They do not
establish unseen-statement accuracy, market demand, willingness to pay,
professional approval, privacy/legal sufficiency or hosted-production
readiness. Keep the business and data-handling gates in
[`READINESS.md`](READINESS.md) open until their separate evidence is recorded.
