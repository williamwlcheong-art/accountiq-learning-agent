---
last_mapped: 2026-12-08
---

# Current Product and Launch Risks

AccountIQ is in private-pilot preparation. The current offer is an operator-run,
manually reviewed valuation pilot. Credit papers are a separate report route;
they are outside the valuation offer and still require separate scope and terms.
The findings below reflect the current worktree and the readiness evidence.

## External launch blockers

### Client data, privacy and service terms

- No business-approved secure intake and report-delivery channel is recorded.
- The local pilot database and uploaded PDFs are not encrypted by the app. The
  encrypted-backup utility does not establish device/destination encryption,
  provider approval, retention, expiry or a successful recovery drill.
- The privacy notice, collection purpose, provider/data-location review,
  retention/deletion schedule, client authority and incident process need owner
  and appropriate legal/privacy review.
- The contracting entity, reviewer authority and credentials, report reliance,
  suitability and escalation rules, final fees/GST, timing and cancellation
  terms are not approved.
- Four independent first-time sessions (two owners, two advisers) have not been
  run. Invitation drafts and the session protocol are prepared, but automated
  tests and an internal walkthrough are not participant acceptance.

Keep customer registration, uploads and checkout closed until these decisions
are documented. Do not use the local test enquiry address as an approved public
business contact.

### Hosting and operations

- FastAPI now fails closed on selected unsafe production settings when the
  deployment explicitly sets `ACCOUNTIQ_DEPLOYMENT_ENV=production`; see the
  startup-preflight evidence. The deployment must actually set this marker.
  No production service with HTTPS, persistent storage, monitoring, support,
  and recovery has been verified.
- Hosting must still configure the environment-specific secret, required
  ingress/request-time limits, abuse controls, and verified backup/restore.
  The Next.js same-origin API proxy means the current browser flow does not need
  a public cross-origin API allowlist.
- SQLite is suitable for local and single-instance pilot use. Multi-instance
  deployment needs a database and file-storage migration plan.
- Checkout and signed payment fulfilment code exist but remain disabled for
  customer use. No production price, payment account, public URL or live
  fulfilment has been approved or verified.

## Data lifecycle and security

- An exact-name-confirmed business-erasure flow is now available in the account
  workspace outside the closed private-pilot mode. It removes one owned
  business's active records and files through the reviewed operator erasure
  utility; processing work and paid/released reports are blocked. The minimal
  erasure log, separate backups and previously downloaded/delivered copies
  remain. Owner/privacy approval of retention, audit and backup-expiry periods
  is still required before real intake; independent acceptance is unrun.
- Deduplication and retention behaviour should be documented for repeated or
  superseding uploads; operators must keep originals and resolve overlapping
  years explicitly.
- Report-viewer ownership and escaped rendering are covered by regression
  tests. Continue adding backend tests for changes to report access, sharing,
  payment state or PDF delivery.
- Registration/company creation and report failure paths return curated
  customer-safe errors in the reviewed flows. Apply the same rule to new routes.
- Non-pilot local admin settings still persist selected configuration to the
  project `.env` and mutate process state. The hosted startup contract requires
  private-pilot mode, where settings writes are rejected; keep that route
  unavailable in hosted deployments. Before enabling non-pilot hosted settings,
  replace this local-only path with a managed secret/configuration mechanism.
  The settings API now returns only the key-configured boolean, not a key
  prefix/suffix; see `docs/pilot/VERIFICATION-RESULTS-2026-12-08-admin-key-scrubbing-r1.json`.
- Keep the legacy frontend disabled by default. New security fixes and browser
  coverage belong in the Next.js app.

## Product and testing boundaries

- The production-only startup guard's focused auth/configuration tests passed
  54 cases; positive synthetic production startup plus negative cookie and
  missing-storage-path checks passed. Production now requires explicit absolute
  data and DB paths outside the source tree, with the DB beneath the data path.
  The full backend suite passed 1,234 tests with 1 skipped. The standalone
  production browser suite passed 99 cases, with five isolated gated routes
  also passing; all 104 unique cases have passing current-build evidence. The
  workspace-deletion path has exact-name confirmation, owner scoping and guards
  for active or paid/released work. This is synthetic local evidence, not
  hosted-service or independent user acceptance. See
  `docs/pilot/VERIFICATION-RESULTS-2026-12-07-workspace-deletion-r1.json`.
- On 7 December, the existing 0.5% balance-sheet tolerance was retested with
  an intentional NZ$3,000 scenario residual. Exact identities remain
  `balanced`; non-zero in-tolerance identities show `within_review_tolerance`
  with the amount and threshold in the source review and both report types.
  The synthetic PDF-to-report run matched 84 rows, resolved six overlaps,
  reconciled scanned FX, and passed valuation/credit content, HTML, PDF and
  visual checks. The latest full backend suite passed 1,222 tests with 1 skipped.
  This is regression coverage only; it does not validate unseen accounts.
- The isolated encrypted backup/restore operator suite passed 12 tests on
  7 December. It covers a WAL-backed synthetic restore, path rebasing, file
  hashes/SQLite integrity, tamper and wrong-passphrase rejection, and
  owner-only modes. The result does not establish an approved off-device
  destination, provider/device encryption, schedule, expiry, retention policy
  or recovery on the intended hosted environment.
- Four independent first-time owner/adviser usability sessions remain unrun.
  The facilitator protocol and invitation drafts exist, but synthetic browser
  tests and internal review are not participant acceptance. Do not claim
  market acceptance or accept client records on this basis.
- Statement extraction, source review, reconciliation, forecast modeling,
  valuation/credit drafts, HTML/PDF rendering, report history, payment records,
  operator review and controlled release are implemented and have synthetic
  regression coverage. This does not establish accuracy on unseen statements,
  independent valuation acceptance or lender acceptance.
- A source-name mismatch now blocks intake/report generation until the owner
  confirms only a same-business legal/trading-name difference; group and other
  related-entity statements cannot use this confirmation. Unreadable names and
  owner-confirmed differences are disclosed as report limitations. The full
  backend suite passed 1,178 tests with 1 skipped, and the targeted wizard
  mismatch browser regression passed. This is synthetic verification, not
  independent user acceptance. See the 6 December identity-gate evidence.
- PDF generation and download paths are implemented and audited. Preserve the
  rule that failed content/PDF audits or incomplete review prevent release.
- An earlier 7 December standalone production browser run passed 98/103 cases
  with five gated skips and no failures. It includes the debt-alias fix and the
  owner-facing warning/confirmation flow. All five gated paths passed against
  that build in isolated configurations. The later workspace-deletion run
  passed 99 default cases and five isolated gates, covering 104 unique cases;
  see `docs/pilot/VERIFICATION-RESULTS-2026-12-07-workspace-deletion-r1.json`.
- A same-page statement-header edge case previously let the first currency and
  scale declaration hide a later conflicting declaration. The rule extractor
  now checks each financial-statement header. Synthetic parser and owner-review
  regressions confirm conflicts are flagged and manual confirmation is refused;
  the latest full backend suite passed 1,195 tests with 1 skipped. See
  `docs/pilot/VERIFICATION-RESULTS-2026-12-07-financial-scale-detection-r1.json`.
- Currency conflicts remain visible when a simultaneous scale conflict hides
  normalized values. Synthetic source-review and report-generation tests show
  both valuation and credit paths blocked with no report created; see
  `docs/pilot/VERIFICATION-RESULTS-2026-12-07-financial-source-conflict-gates-r1.json`.
- A reported total debt that materially differed from current/non-current
  components could previously flow into valuation and credit ratios despite a
  visible reconciliation warning. The current code blocks valuation debt use
  pending owner confirmation, withholds conflicted historical debt/leverage
  metrics and leaves credit headroom unresolved. Synthetic regressions and the
  latest full-suite result are recorded in
  `docs/pilot/VERIFICATION-RESULTS-2026-12-07-debt-component-confirmation-r1.json`.
- If recognized short-term or long-term debt captions conflict, a separate
  maturity-unspecified debt line could previously let a partial sum flow into
  valuation and credit papers. Current code withholds aggregate debt and
  requires owner confirmation; credit net debt, historical leverage and
  headroom remain unavailable. The full backend suite passed 1,195 tests with
  1 skipped; see
  `docs/pilot/VERIFICATION-RESULTS-2026-12-07-debt-alias-conflict-aggregation-r1.json`.
- E2E tests use a generated temporary database and file directory outside the
  repository. Explicit E2E path overrides are reset by the launcher and must
  never point at user, demo or pilot data.
- List endpoints and storage have not been load-tested at scale. Add pagination
  and capacity review before a larger multi-customer deployment.

## Technical debt

- `backend/main.py` contains most route and background-task wiring; extract
  modules as the backend grows.
- Replace the deprecated FastAPI startup event with a lifespan handler.
- Replace manual SQLite `ALTER TABLE` migrations with versioned migrations
  before production data is established.
- Continue running synchronous document-processing libraries in an executor
  from async routes.
