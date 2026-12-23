# Local facilitator review

The disposable usability sandbox links to **Facilitator observation sheets**.
The page is available only on loopback with the sandbox and test settings
enabled. It is absent from normal customer and production routes.

The launcher reads the optional private `ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL`
setting from `web/.env.development.local`. A shell value overrides it. The
address is used for local unsent enquiry drafts in development and standalone
previews. Public contact approval stays off. With the same setting exported,
run `node scripts/verify_usability_preview.mjs http://127.0.0.1:3000 --contact-only`
to check the links without opening an email application.

Use the [public pages protocol](FIRST-TIME-USER-SESSIONS.md) and
[workspace protocol](AUTHENTICATED-USER-SESSIONS.md) for the opening script,
neutral prompts, interpretation rubric and safe handling instructions. The
sheet includes task prompts and requires consent before recording. If a
participant declines anonymous notes, do not create a record.

1. Choose the anonymous code O1, O2, A1 or A2, the protocol, date and device.
2. Record each first attempt, time, confidence and severity. Add only
   non-identifying observations. Never enter names, contacts, credentials,
   client details or financial figures.
3. Add the session and download its JSON before leaving the page. The page
   keeps records in memory only and sends nothing to the server. Reloading or
   navigating away loses the current review.
4. Import downloaded records into the same page to compare sessions. Each
   code and protocol can appear once. The summary reports coverage by role
   and device, task outcomes, confidence, time and issue severity. Download
   the summary without free-text notes if needed. The summary includes a
   prioritised follow-up list with anonymous session codes and suggested next
   actions. Assisted or incomplete tasks and confidence scores of 1–2 are
   flagged for investigation even when no material issue was scored.
5. A severity-three issue requires a fresh retest. Two material issues on the
   same task warrant revision and retesting. Review the observations alongside
   the protocol before deciding what to change.

The protocol coverage section shows missing participant codes for each task,
the public-page desktop and mobile checks, and follow-up codes for critical,
material, incomplete or assisted observations. The downloaded summary includes
the same structured audit without free-text notes. Duplicate codes are excluded
from coverage until resolved. The audit describes supplied records and cannot
verify that participants were independent or that a fresh retest occurred.
Record retest evidence and the release decision separately.

Keep downloaded files outside the repository in an appropriate private
location. The tool does not establish participant identity, independent
acceptance, market demand or professional approval. Do not use real statements
or client records in these sessions.

## Self-guided reviews

Participants can download a self-guided review from the same local page.
In Collect self-guided reviews, assign an anonymous code matching the role and
import each JSON file. Reuse the same code for that participant across review
areas. Remove a previous import before replacing it. Download the separate
self-reported summary before leaving the page.

The summary download also contains the anonymous structured records and their
assigned codes. To resume, open an empty collector and use Restore saved
collection JSON. The tool validates the records and recalculates the summary.
Older summary-only downloads cannot be restored. Keep the downloaded file in
an appropriate private location.

The page warns before leaving with unexported observations or self-guided
answers. Browser warnings depend on browser support. Download records and
summaries before closing the page.

Self-reported clarity is not an observed task outcome. Review it alongside
facilitated observations and retain the independent acceptance decision.
