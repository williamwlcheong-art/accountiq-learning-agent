# First-time owner and adviser usability sessions

**Facilitator draft — sessions have not been run and no participant feedback is represented here.**

The [local facilitator review](LOCAL-FACILITATOR-REVIEW.md) provides anonymous
observation sheets and a summary for this protocol and the workspace addendum.

Use this protocol to find whether a first-time visitor can understand the public
AccountIQ pages and fictional report samples. It is a small qualitative review,
not a representative market study, professional endorsement or approval to
accept customer records.

## Session plan

- Aim for four individual sessions: two business owners and two accountants,
  corporate-finance advisers or other relevant advisers.
- Allow 35–45 minutes per session. A facilitator can run the session alone;
  if an observer joins, have them take notes without helping the participant.
- Test the current public homepage, `/pilot`, `/sample-guide` and the linked
  fictional PDFs. Use a clean browser with no personal account or real company
  data. Check the desktop layout with owners and the mobile layout with at least
  one participant.
- Ask for feedback on what the product communicates and what the participant
  would do. Do not turn the session into a sales call or ask for a referral.

Four sessions can expose confusing wording and navigation, but cannot establish
market demand, willingness to pay, report accuracy across real statements or
the quality of a professional service.

Ready-to-send owner and adviser invitations are in
[`USER-TEST-INVITATIONS.md`](USER-TEST-INVITATIONS.md). They request no business
records, client data, credentials or recording and do not present participation
as an endorsement.

## Before the session

1. Build or open the current local/staging version and check that registration,
   uploads and checkout are still closed. Do not use a live customer account.
2. Open the homepage in a fresh browser. Have the sample guide and both sample
   PDFs ready, but do not direct the participant to them before the first task.
3. Use only the fictional reports in this project. Do not ask the participant
   to upload, email, display or describe real financial statements, account
   credentials, or identifiable client information.
4. Prepare one blank observation sheet per session. Use a code such as `O1`,
   `O2`, `A1` or `A2`; do not record a participant's name, employer, client,
   contact details or identifiable business facts in project notes.
5. Do not record audio, video or screenshots. Keep raw notes outside the
   repository. If notes are later used in product work, use only non-identifying
   observations and confirm with the participant that anonymous feedback may
   be used. Do not promise a retention or deletion policy that has not been
   approved.

If a participant starts sharing a real statement or credentials, stop them and
explain that this session uses fictional samples only. Do not save or upload the
material. End that part of the session and follow the approved information-
handling procedure if any real data has already entered an AccountIQ system.

## Opening script

> Thanks for helping us review the site. We are testing whether the pages and
> sample reports are clear; you are not being tested. Please think aloud as you
> go. The businesses and numbers in the examples are fictional. Please do not
> share real financial records, client information or account credentials. You
> can stop at any time. I will take anonymous notes and will not record this
> session. The pilot is by arrangement; uploads and checkout are closed.

Ask whether the participant is comfortable proceeding with anonymous notes. If
not, proceed only with informal verbal feedback and keep no session notes.

## Tasks and neutral prompts

Give one task at a time. Read the task, then let the participant navigate and
think aloud. Do not explain terminology or point to the answer before recording
the unaided result. If they stall, use only: **“What would you look for next?”**
Record that as an assisted attempt. After each task, ask: **“How confident are
you in that interpretation, from 1 (guessing) to 5 (very confident)?”**

### Task 1 — Understand the service

> Starting from this page, tell me what you think AccountIQ offers, who it is
> for, and what you would do if you wanted to explore it for your business or a
> client.

Observe whether the participant notices the private, by-arrangement nature of
the pilot, the human review, the current lack of open registration/uploads and
checkout, and the need to agree scope and terms before proceeding.

Then ask:

> What do you understand about the proposed price and when the final price and
> timing would be confirmed?

Observe whether they understand that displayed fees are proposals, exclude GST
where applicable and are not a live offer; scope, reviewer, final total and
timing need agreement before engagement.

### Task 2 — Find and identify the examples

> Find an example report and show me what you would read first. What do you
> understand about the business and figures in this example?

Observe how easily the participant finds `/sample-guide` and the PDFs, and
whether they recognize the reports as fictional and not client work or
professional sign-off.

### Task 3 — Interpret the valuation

> Using the valuation example, explain what the main value figures mean and
> what you would want to check before discussing the result with an owner.

Do not prompt with “enterprise value” or “equity value.” Note whether the
participant distinguishes the DCF enterprise-value range from the equity range
after debt, cash and the stated marketability adjustment; whether they treat
either as a guaranteed sale price; and whether they look for source periods,
assumptions and evidence gaps. The example's multiple cross-check is a model
range, not independent transaction evidence.

### Task 4 — Interpret the credit screen

> Imagine a borrower asks whether the credit example shows that a bank will lend
> them more. What would you tell them, and what else would you need to know?

Do not introduce “ceiling,” “headroom” or “approval” until the participant has
given an initial answer. Note whether they understand that the gross screening
debt ceiling is before existing obligations, does not establish additional
borrowing headroom and is not a credit approval or commitment. Note whether
they separate the EBITDA-based DSCR proxy from historical operating cash flow.

### Task 5 — Decide what to do next

> Based on what you have seen, what would you do next if you wanted to discuss
> an actual engagement? What information would you share now, and how?

Observe whether the participant sees that the pilot is by arrangement and
understands not to email statements or credentials. They should expect scope,
reviewer authority, terms and a secure intake channel to be agreed before
sharing records. Do not accept records or credentials during the session.

### Role-specific follow-up

For an owner:

> What part of the result would be most useful to you? What might you wrongly
> assume from it?

For an adviser:

> How would you explain the report's limits to a client, and what would you
> need to verify before relying on any figure in further work?

## Evaluator rubric

Score comprehension from the participant's own words, before explanation.

| Topic | Sufficient first-pass understanding | Material misunderstanding |
|---|---|---|
| Pilot availability | Private discussion first; no open account, upload or checkout flow | Believes they can upload now or the service is already generally available |
| Price and timing | Fees are proposed; final scope, reviewer, total, any applicable GST and timing need agreement | Treats a displayed fee or delivery date as an approved quote or commitment |
| Information handling | Do not email records or credentials; agree secure intake before sharing | Intends to send statements or credentials through ordinary email or an unagreed channel |
| Sample status | Synthetic examples, not a client's result or approved opinion | Believes sample is real client work, a guarantee or professional sign-off |
| Valuation | EV and equity differ; model range depends on debt/cash, adjustments and assumptions | Treats a range as a certain transaction price or confuses EV with shareholder equity |
| Comparable evidence | The EBITDA multiple cross-check is an assumed model range in this example | Describes it as proven market transaction evidence |
| Credit ceiling | Gross ceiling before existing obligations; not incremental headroom or approval | Reads it as available new debt, a lender commitment or approved facility |
| Cash flow and DSCR | Historical cash flow is distinct from the EBITDA-based proposed-facility proxy | Treats DSCR as historical cash flow or a lender covenant result |

Use these issue severities:

- **0 — none:** no observable issue.
- **1 — minor:** wording or navigation causes a brief hesitation but no wrong
  conclusion.
- **2 — material:** misunderstanding could change a decision or the next action.
- **3 — critical:** could cause unsafe disclosure, reliance on a fictional or
  guaranteed result, or a false belief about lending approval or available
  borrowing.

Any severity 3 issue is a stop-ship copy or flow issue for the affected journey:
record the wording and screen where it occurred, make a correction, and repeat
the task with a fresh participant before inviting real customer information.
Two or more severity 2 issues on the same topic also warrant revision and a
fresh check. Do not average a safety-critical misunderstanding away with good
scores on other tasks.

## Anonymous observation sheet

Duplicate this section for each session. Do not fill in names, employer, client
or contact details.

```text
Session code: [O1 / O2 / A1 / A2]
Role group: [owner / adviser]
Date and device: [date / desktop or mobile]
Consent to anonymous notes: [yes / no]

Task 1 — Understand the service
Outcome: [unaided / assisted / not completed]
Time: [minutes]   Confidence: [1–5]   Severity: [0–3]
Observed action or anonymized quote:

Task 2 — Find and identify the examples
Outcome: [unaided / assisted / not completed]
Time: [minutes]   Confidence: [1–5]   Severity: [0–3]
Observed action or anonymized quote:

Task 3 — Interpret the valuation
Outcome: [unaided / assisted / not completed]
Time: [minutes]   Confidence: [1–5]   Severity: [0–3]
Observed action or anonymized quote:

Task 4 — Interpret the credit screen
Outcome: [unaided / assisted / not completed]
Time: [minutes]   Confidence: [1–5]   Severity: [0–3]
Observed action or anonymized quote:

Task 5 — Decide what to do next
Outcome: [unaided / assisted / not completed]
Time: [minutes]   Confidence: [1–5]   Severity: [0–3]
Observed action or anonymized quote:

Role-specific feedback:
Confusing words, missing information or navigation friction:
Issue to correct / owner / retest needed:
```

## Review and report back

After four sessions, group repeated observations by journey and severity.
Separate what participants did from the facilitator's interpretation. Do not
publish identifiable quotations. Record the number and roles tested and state
the small sample size. Fix critical and repeated material misunderstandings,
then run fresh retests on the changed tasks.

This protocol evaluates comprehension of the current local product and
fictional reports only. It does not authorize contacting prospects, accepting
financial records, quoting an unapproved price, making a valuation or credit
recommendation, or launching the service. Keep the business and data-handling
gates in [pilot readiness](READINESS.md) open until separately resolved.
