# AccountIQ Web

Next.js App Router frontend for AccountIQ.

FastAPI remains the backend of record. Browser requests go through the same-origin runtime proxy:

```text
/api/backend/:path* -> web/app/api/backend/[...path]/route.ts -> FASTAPI_ORIGIN/:path*
```

## Development

Start FastAPI from the repo root:

```bash
source venv/bin/activate
cd backend
uvicorn main:app --reload --port 8765
```

Start Next.js from `web/`:

```bash
npm run dev
```

Open:

```text
http://localhost:3000
```

## Pilot enquiry contact

For a local development preview, set `NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL` in
`web/.env.local`. The production build ignores that local test value. To show a
public contact in a production build, set both
`ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED=true` and
`ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL` after approving the address for public
display. The approved address appears in the rendered page; it is not sent
automatically. Every build scans its server and standalone artifacts to ensure
that a configured local test address is absent.

## Scripts

```bash
npm run typecheck
npm run lint
npm run build
npm run test:e2e
npm run test:e2e:prod
npm run test:e2e:pilot-prod
npm run openapi:fetch
npm run openapi:types
```

## E2E

`npm run test:e2e` starts:

- FastAPI via `../scripts/start-e2e-backend.sh`
- Next.js via `npm run dev`

The E2E backend uses `ACCOUNTIQ_E2E_MODE=true` and a fresh temporary SQLite database and PDF directory outside the repository. Set `ACCOUNTIQ_E2E_DB_PATH` and `ACCOUNTIQ_E2E_DATA_DIR` only when a test needs explicit paths; the standard runner never resets a tracked database.

`npm run test:e2e:prod` builds Next.js first, then runs the same Playwright suite against the standalone production server.

`npm run test:e2e:pilot-prod` builds Next.js, then runs the private-pilot operator sign-in and enquiry journey against the standalone production server. It uses the reserved `.invalid` test address and inspects the link without opening an email app or sending a message.
