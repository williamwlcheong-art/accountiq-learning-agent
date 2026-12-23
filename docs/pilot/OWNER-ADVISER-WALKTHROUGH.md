# AccountIQ local walkthrough

Start the disposable preview from the project directory with
`scripts/start-owner-adviser-walkthrough.sh`. Open the
[local preview](http://127.0.0.1:3560/) on the facilitator’s computer. Stop it
with Ctrl-C to erase the temporary test store. If those ports are in use,
set `ACCOUNTIQ_USABILITY_FRONTEND_PORT` and `ACCOUNTIQ_USABILITY_BACKEND_PORT`
to unused local ports before starting. Use fictional details and the supplied
synthetic statement pack.
The preview permits test registration and uploads. The private pilot proposal
remains subject to approval and has no public checkout or secure intake channel.

## Business owner

1. Open the sample guide to see the fictional valuation and credit reports.
   Check the sample labels and limitations before interpreting the figures.
2. In the preview, create a disposable account and add a fictional business.
   Download the fictional statement PDF from the homepage’s local sandbox banner
   and upload it.
3. Review the source pages, period, currency and units. Resolve any requested
   confirmations before choosing a report. Check the balance-sheet and cash-flow
   summaries for missing figures or reconciliation warnings.
4. Open the optional three-year scenario. Review starting figures and enter
   tax, capital expenditure, interest and repayments. Use the yearly schedules
   when assumptions change. Run the model and inspect closing cash, debt and
   the balance-sheet check. Save a named checkpoint, change an assumption and
   save a second checkpoint. Compare their annual assumptions and download the
   comparison CSV if useful. Restore one and check that the
   report appendix is not selected. Try a downside sensitivity and download the Excel model.
5. Review the valuation questions and draft status. The scenario is included in
   a report only when explicitly selected. Private-pilot release requires operator review.

## Adviser

Follow the same steps using a separate fictional client name. Check the
statement provenance, EBITDA adjustments, working-capital basis and debt
scope before interpreting valuation or credit screens. Confirm that client
work stays within the test account. Record the assumptions and limitations
you would discuss with the owner. The workspace does not share records with
another adviser or owner account.

## Facilitator

Use the [public session protocol](FIRST-TIME-USER-SESSIONS.md) and
[workspace protocol](AUTHENTICATED-USER-SESSIONS.md) with the local
[observation sheets](http://127.0.0.1:3560/usability-review). Record anonymous
first attempts and download the notes before leaving. No independent sessions
or acceptance are claimed by this guide. Do not use real client records,
credentials or financial figures in the preview.
