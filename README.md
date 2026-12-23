# AccountIQ Learning Agent

AccountIQ is a financial intelligence prototype for SME business owners. Users upload financial statements, complete business-profile intake, and generate first-draft professional reports such as valuation advisory, bank credit papers, financial forecasts, capital raising documents, and information memorandums.

## Architecture

- `backend/` - FastAPI backend, SQLite persistence, uploads, ingestion, valuation, report generation, and email.
- `sector_reports/` - versioned New Zealand sector and sub-sector research used by valuation and credit-paper market sections.
- `web/` - Next.js App Router frontend for login, wizard, admin workflows, and E2E tests.
- `frontend/` - legacy vanilla SPA kept as an opt-in rollback/reference fallback.
- `.planning/` - project, roadmap, codebase, and phase planning docs.

FastAPI remains the backend of record. The Next.js frontend calls `/api/backend/*`, which is proxied at runtime to `FASTAPI_ORIGIN`.

## Current Development and Pilot Status

AccountIQ is still in development. The current customer route is a proposed,
operator-run valuation pilot by arrangement; public registration, customer
uploads and online checkout are closed. Credit-paper generation is available
for testing as a separate report route, but is not included in the current
valuation pilot offer. The public pages label sample reports as fictional and
fees as proposals. Do not treat them as an approved live offer.

The primary application is `web/`, with FastAPI as the backend of record.
Current work includes owner/adviser business workspaces, source-reviewed
statement extraction, historical balance-sheet/cash-flow analysis, editable
scenarios, valuation and credit-paper drafts, operator review and controlled
report release. See `docs/pilot/READINESS.md` for the tested behavior and the
remaining commercial, privacy, hosting and independent-user gates. The paid
Valuation Advisory implementation plan is
`docs/superpowers/plans/2026-07-01-paid-valuation-mvp.md`.

The private-pilot enquiry link is intended for an initial scope discussion. A
local development address is test-only; a production page displays a contact
only after a separate public-contact approval setting is enabled. It does not
send email automatically. The latest contact-gate and production-browser
evidence is in
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-production-contact-gate-r1.json`.

The app has not been deployed as an internet-facing customer service. Do not
open registration, uploads or checkout until the contracting entity, reviewer
authority, approved terms/pricing, privacy and retention arrangements, secure
hosting/intake, off-device backup and restoration, and independent owner/adviser
acceptance are resolved. Keep `frontend/` as the legacy reference only.

## Local Development

Create `.env` from `.env.example`, then start the two runtimes.

Backend:

```bash
source venv/bin/activate
cd backend
uvicorn main:app --reload --port 8765
```

In a linked git worktree that does not have its own `venv/`, use the parent checkout virtualenv, for example `source ../../venv/bin/activate`.

For local valuation-flow testing without an OpenAI key or login, use explicit
demo mode:

```bash
scripts/start-demo-backend.sh
```

This starts FastAPI with `ACCOUNTIQ_DEMO_MODE=true` and
`ACCOUNTIQ_AUTH_DISABLED=true` by default. Demo mode is labelled in the wizard,
browser report, PDF cover/pages, and sample filenames so simulated research or
valuation figures are not confused with client work. The auth bypass creates a
local `demo@accountiq.local` user so you can open `http://localhost:3000/wizard`
directly without registering.

To test demo mode while keeping login enabled, run:

```bash
ACCOUNTIQ_AUTH_DISABLED=false scripts/start-demo-backend.sh
```

Frontend:

```bash
cd web
npm install
npm run dev
```

Open `http://localhost:3000`.

The legacy UI is available at `http://localhost:8765/app` only when `ACCOUNTIQ_SERVE_LEGACY_FRONTEND=true`.

## Sector Research Library

AccountIQ includes a local, source-backed library for logistics, construction,
retail, hospitality, manufacturing, professional services, early childhood
education and care, and import distribution. Each pack includes sub-sector
profiles, credit risks and mitigants, monitoring KPIs, valuation considerations,
market-section drafting context and primary New Zealand source links.

The backend matches the company sector and description to one pack and records
the selected sector, sub-sector, review date, sources and limitations in the
report's retained research evidence. This works with OpenAI provider research
and deterministic no-key evidence reports. The packs are generic context only:
they do not establish borrower facts, current transaction multiples, asset
values, funding costs or a credit decision.

See `sector_reports/README.md` for the evidence boundary and update process. The
folder can be overridden with `ACCOUNTIQ_SECTOR_REPORT_DIR` when a deployment
mounts the same validated library in a different location.

## Valuation Report Artifacts

Generate deterministic sample artifacts without a live API key:

```bash
source venv/bin/activate
python scripts/generate_sample_valuation_html.py
python scripts/generate_sample_valuation_pdf.py
```

Both generators are quality-gated by default. The HTML generator audits the
structured valuation-report content before rendering and audits the rendered
browser report after writing. The PDF generator audits the same structured
content before rendering and audits the rendered PDF after writing. A failed
audit stops the generated artifact from being treated as valid sample output.

The default outputs are:

- `output/html/accountiq-demo-sample-indicative-valuation.html`
- `output/pdf/accountiq-demo-sample-indicative-valuation.pdf`

Audit existing artifacts explicitly when reviewing a saved report pack, a live
smoke output, or an artifact generated outside the default sample commands:

```bash
python scripts/audit_valuation_report.py --html output/html/accountiq-demo-sample-indicative-valuation.html --demo-mode
python scripts/audit_valuation_report.py --pdf output/pdf/accountiq-demo-sample-indicative-valuation.pdf --demo-mode
```

Render key PDF pages and build the visual parity review pack:

```bash
python scripts/render_valuation_pdf_preview.py --pdf output/pdf/accountiq-demo-sample-indicative-valuation.pdf --pages auto
python scripts/render_reference_pdf_pages.py --write-template
python scripts/build_valuation_visual_parity_pack.py --write-reference-template
python scripts/build_valuation_visual_parity_pack.py
```

The visual review pack is written to `output/html/valuation-visual-parity-review.html`.
It links rendered AccountIQ pages to the example-report parity checklist. It does
not replace a final side-by-side review against the original example PDFs. When
original PDFs are available, copy
`tmp/pdfs/reference-examples/reference-pdf-map.template.json` to
`reference-pdf-map.json`, fill in the PDF paths and reference page numbers, then run:

```bash
python scripts/render_reference_pdf_pages.py --spec tmp/pdfs/reference-examples/reference-pdf-map.json
python scripts/build_valuation_visual_parity_pack.py --reference-manifest tmp/pdfs/reference-examples/reference-manifest.json
```

If page images are already prepared, you can instead copy
`tmp/pdfs/reference-examples/reference-manifest.template.json` to
`reference-manifest.json`, fill in the image paths, and pass the same
`--reference-manifest` option.

For provider-backed smoke testing, configure a real `OPENAI_API_KEY`, keep `ACCOUNTIQ_DEMO_MODE=false`, then run:

```bash
python scripts/run_live_valuation_smoke.py
```

## Tests

Backend:

```bash
python -m pytest tests -q
```

Focused valuation/report checks:

```bash
python -m pytest tests/test_report_rendering.py tests/test_report_quality.py tests/test_pdf_delivery.py tests/test_report_viewer.py tests/test_sample_html_generator.py tests/test_sample_pdf_generator.py -q
python -m pytest tests/test_report_prompts.py tests/test_report_generation_validation.py -q
python -m pytest tests/test_sector_library.py tests/test_research_loop.py -q
python -m pytest tests/test_local_demo_config.py tests/test_admin_gate.py tests/test_wizard_endpoints.py -q
```

Frontend:

```bash
cd web
npm run typecheck
npm run lint
npm run build
npm run test:e2e
npm run test:e2e:prod
```

Playwright uses deterministic E2E mode through `scripts/start-e2e-backend.sh` and a generated temporary SQLite database and PDF directory outside the repository. The normal runner removes this temporary root after the suite; explicit `ACCOUNTIQ_E2E_DB_PATH` and `ACCOUNTIQ_E2E_DATA_DIR` overrides are reset by the backend launcher, so do not point them at local or pilot data.

## Agent Notes

Coding-agent guidance lives in `AGENTS.md`. Next.js-specific warnings for the `web/` subtree live in `web/AGENTS.md`.
