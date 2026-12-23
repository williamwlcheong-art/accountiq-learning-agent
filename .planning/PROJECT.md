# AccountIQ

## What This Is

AccountIQ is an SME financial intelligence application in development. The current customer workflow accepts financial statements, reconciles extracted figures, and prepares valuation advisory reports and bank credit screening papers for professional review. Access is by arrangement: public registration and checkout remain closed. Forecasts, capital raising documents and information memorandums are future report types, not current customer features.

## Core Value

A business owner or adviser can organise separate businesses under one account, select uploaded financial statements, and prepare a first-draft report for review. Owners can work on their own business; advisers can keep client work together without sharing one client's records with another. Generated outputs are screening or advisory drafts and are not automatically ready for lending or transaction reliance.

## Requirements

### Validated

<!-- Capabilities that already exist in the codebase. -->

- ✓ PDF text extraction with pdfplumber + OCR fallback for scanned pages — existing
- ✓ Excel ingestion (.xlsx/.xls/.xlsm via pandas) — existing
- ✓ OpenAI Responses API extraction/report generation with structured output and hosted research when configured — current integration
- ✓ Deterministic extraction and evidence-mode report fallback without a provider key — current integration; it must not be presented as provider-backed work
- ✓ Pattern learning (label → canonical key mapping improves over time) — existing
- ✓ Company and document management (CRUD + upload flow) — existing
- ✓ Next.js frontend UI for auth, wizard, admin dashboard, companies, uploads, documents, financials, patterns, settings — Next.js refactor
- ✓ Account-scoped business workspace for owners and advisers, including saved statement reuse and latest report links — active worktree
- ✓ CORS restricted to localhost:8765 (no wildcard) — Phase 1
- ✓ Filename sanitisation via Path(file.filename).name — Phase 1
- ✓ User/AI text is rendered safely in the Next.js UI, and report HTML is escaped and audited — current frontend/report path
- ✓ Registration + login with Argon2-hashed passwords and HttpOnly/SameSite=Lax cookies — implemented; public registration is closed by default
- ✓ JWT session cookies (7-day expiry, 15 protected routes) — Phase 1
- ✓ Frontend auth wall gates the app via `/auth/me` and role-based Next.js redirects — Phase 1 + Next.js refactor

### Active

<!-- Hypotheses — all in scope for v1. -->

**Extraction quality:**
- ✓ Correctly extract all major statement types: income statement, balance sheet, cash flow, changes in equity — Validated in Phase 4: Extraction Quality
- ✓ Handle sign conventions correctly (_normalize_signs pure function, cost keys flipped) — Validated in Phase 4: Extraction Quality
- ✓ Assign financial data to the correct fiscal period (no period mismatch) — Validated in Phase 4: Extraction Quality
- ✓ Map non-standard line item labels to canonical keys (CF_SYNS, EQ_SYNS, AU/NZ SME synonyms) — Validated in Phase 4: Extraction Quality
- ✓ Extract multi-page statements without dropping rows (filter-then-sort, lowest-score eviction) — Validated in Phase 4: Extraction Quality

**File format coverage:**
- ✓ Support Word documents (.docx) as an upload format (extract_docx_text via python-docx) — Validated in Phase 4: Extraction Quality
- ✓ Support scanned image-only PDFs (OCR at 300 DPI, 100% row recovery verified) — Validated in Phase 4: Extraction Quality
- [ ] Support structured HTML financial filings

**Business profile and valuation intake:**
- [~] User can provide the minimum private valuation facts needed for the valuation report — active worktree uses five required answers with progressive disclosure
- [~] User can provide optional public-source hints and private context without making the first valuation screen feel like a long questionnaire
- [~] User can review earnings adjustments separately from valuation questions, with examples of what to adjust and what to leave alone
- [ ] User can manage a durable full business profile outside the valuation flow (industry, products/services, market position, management team, EBITDA adjustments)

**Authentication & accounts:**
- [~] Registration and login are implemented; new public account creation is closed by default and existing users can sign in
- ✓ Each user's companies and documents are isolated (no cross-user data leakage) — Validated in Phase 2: Multi-User Data Isolation
- ✓ One owner/adviser account can list several businesses, see processing and report status, reopen completed statements, and open the latest report — active worktree
- [ ] User can manage their account and report purchase history

**Report generation:**
- [~] Valuation report — active worktree includes computed DCF, WACC scenarios, multiples cross-check, sensitivity, source trail, management-input trail, and report-quality gates
- [~] Bank credit paper — current output is a source-linked screening draft with debt, balance-sheet and cash-flow caveats; lender-specific repayment, security and approval evidence can remain outstanding
- [ ] Financial forecast — forward projections based on historical financials and growth assumptions
- [ ] Capital raising document — investor-ready summary of business and financials
- [ ] Information memorandum (IM) — full document suitable for selling the business

**Report delivery:**
- [~] Web viewer — active worktree includes professional valuation browser report structure and safe source-link rendering
- [~] PDF export — active worktree includes professional valuation PDF rendering and artifact audits
- [~] Valuation checkout and human-review path are implemented but disabled until approved pricing, terms, processor configuration and public access decisions are supplied; no live payment or hosted fulfilment has been verified

### Out of Scope

- Full advisor-replacement quality — first-draft quality is the bar; a professional can edit and finalise
- Shared client workspaces, invitations and multi-user teams — v1 lets one business owner or adviser manage multiple businesses under one account; clients do not sign into that adviser account
- API access or third-party integrations — web UI only for v1
- Automated financial ratio dashboards — focus is on narrative reports, not analytics screens

## Context

- The backend is Python FastAPI with SQLite (`aiosqlite`). The primary frontend is a Next.js App Router app in `web/`; `frontend/index.html` is an opt-in legacy fallback.
- The AI integration uses the OpenAI Responses API with structured output and hosted research. Deterministic evidence mode is available without an AI key; it is distinct from provider-backed output.
- Local demo/E2E modes are test configurations. Customer registration and valuation checkout are closed by default; bank credit is available only by arrangement. The private pilot uses a separate local data store and manual operator review.
- Commercial/production gates remain: approved contracting and reviewer authority, price/GST and engagement terms, secure intake and delivery, retention and encrypted backup decisions, hosted infrastructure, and live payment configuration. The project has not verified an internet-exposed production deployment. See `docs/pilot/READINESS.md`.
- The codebase map is at `.planning/codebase/` — read it before planning any backend phase.

## Constraints

- **Tech stack**: Python FastAPI + SQLite + Next.js — keep FastAPI as the backend of record for uploads, extraction, reports, and DB writes
- **AI**: OpenAI Responses API — current provider integration; deterministic evidence mode is not a substitute for a provider-backed report
- **Quality bar**: Report output must be first-draft quality — accurate enough that a professional would use it as a starting point, not start over
- **Security**: Auth, input sanitisation, and CORS lockdown must ship before any external user access
- **No lockfile**: `requirements.txt` uses `>=` constraints — pin versions when adding dependencies to avoid reproducibility issues

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Pay-per-report (not subscription) | Matches infrequent, high-value use case for SME owners | — Commercial terms pending approval |
| First-draft quality bar | Makes accuracy achievable; professionals still add value | — Accepted; professional review remains required |
| Valuation-first self-serve wedge before all five report types | Trust and willingness-to-pay are best proven with one high-value report before broadening the questionnaire/report surface | — Accepted for MVP |
| Keep FastAPI as backend of record and migrate UI to Next.js | Preserves working ingestion/report engine while fixing frontend maintainability | — Accepted |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-12-05 - private, manually reviewed valuation pilot remains the release path; current sample PDFs and interactive scenario guide are versioned, while customer intake, terms, privacy, reviewer, hosting and independent-user gates remain open. See `docs/pilot/READINESS.md`.*
