# Private pilot operator runbook

## Recover interrupted statement extraction

After a crash, stop all workers using the store and take an encrypted backup.
Inspect the affected statements using the absolute database path.

```bash
venv/bin/python scripts/recover_interrupted_statements.py --database /absolute/path/to/accountiq.db
```

After identifying the interrupted statements and confirming all workers have
stopped, mark only those statements failed.

```bash
venv/bin/python scripts/recover_interrupted_statements.py \
  --database /absolute/path/to/accountiq.db --document-id 123 \
  --apply --confirm-all-workers-stopped
```

Recovery preserves existing financial rows. Restart the service and review the
statement before retrying through the normal operator workflow. Reviewed
amounts must be restored before the retry can proceed.

## Recover an interrupted report after a restart

If a report remains queued or generating after a crash, first confirm that
**all** AccountIQ backend workers using the store have stopped. Take an
encrypted backup using the procedure below. The recovery tool defaults to
read-only inspection and prints report IDs and statuses only.

```bash
venv/bin/python scripts/recover_interrupted_reports.py --database /absolute/path/to/accountiq.db
```

After checking the affected IDs and confirming the workers are stopped, mark
only the interrupted reports failed. Repeat `--report-id` for each selected ID.

```bash
venv/bin/python scripts/recover_interrupted_reports.py \
  --database /absolute/path/to/accountiq.db --report-id 123 \
  --apply --confirm-all-workers-stopped
```

Restart the service and use the normal operator report retry workflow. It
rechecks source figures and payment requirements. Recovery clears report
release approvals and preserves payment records. Record the incident and
selected IDs in the approved operations log. Never run the apply command
against a store with active workers.

This is the authoritative operating procedure for the first two proposed pilots.
Keep this service private. The current launchers are for loopback/local operation;
customers do not need accounts or access to William's computer.

## 1. Approve the engagement before handling client records

Resolve OFFER-DRAFT.md's entity, reviewer, price/GST, payment, timing, scope,
reliance, privacy and cancellation decisions. Confirm suitability and the client's
authority to supply the records. Use an existing business-controlled secure file
channel with named recipients and access controls. Do not request open public
links, send credentials, or use a personal public file share for accounts.

## 2. Prepare the local operator workspace

Use the existing project virtual environment and installed frontend dependencies.
Keep SECRET_KEY private in the project's ignored .env; it must be at least 32
characters. Generate a random value locally if needed. Do not put it in these docs.
The pilot refuses the no-auth bypass. Existing normal/demo data remains separate.

Create the authorised operator account once (the script prompts for a password):

```bash
venv/bin/python scripts/pilot_operator.py create-operator --email YOUR_AUTHORISED_OPERATOR_EMAIL
```

Start the private backend:

```bash
scripts/start-pilot-backend.sh
```

In another terminal:

```bash
cd web
npm run dev
```

The Next.js dev server binds to `127.0.0.1` by default for local privacy. If
port 3000 is already in use, choose an unused loopback port:

```bash
npm run dev -- --port 3001
```

If the backend is using a different port, start it with the matching pilot port:

```bash
ACCOUNTIQ_PILOT_PORT=8766 scripts/start-pilot-backend.sh
```

Then set its origin in the frontend terminal:

```bash
FASTAPI_ORIGIN=http://127.0.0.1:8766 npm run dev
```

Open http://127.0.0.1:3000/login. The pilot closes registration, restricts intake
and generation to admins, permits valuations only, and suppresses automatic report
emails. Visit /pilot for the draft offer and /admin/pilot for the review queue.
The default pilot store is data/pilot/accountiq.db plus data/pilot/pdfs and exports.
Do not copy the synthetic verification login into this real operator store.
If the launcher uses a custom `ACCOUNTIQ_PILOT_DATA_DIR` or a nested
`ACCOUNTIQ_PILOT_DB_PATH`, pass the same resolved locations to `pilot_operator.py`
with `--data-dir` and `--db-path` before the subcommand. The operator CLI also
reads those environment variables, but explicit flags make the target visible.
The database must resolve inside the private data directory.

The backend launcher also binds only to `127.0.0.1`. Do not change either host
to `0.0.0.0`, expose a development server to the internet, or use a public
tunnel for client records.

Sign-in is limited across workers sharing the SQLite store to 10 attempts per
account in 15 minutes and 300 attempts in 60 seconds across the service.
Successful sign-in clears the account counter. Counters use keyed digests and
expired entries are removed at startup and on subsequent sign-in attempts.
The service-wide limit can temporarily affect legitimate users during an attack.
For a hosted pilot, configure and verify additional rate limits at the trusted
reverse proxy, including per-client limits and request-size limits. Do not trust
client-supplied forwarding headers. Monitor authentication failures and 429s
without logging passwords or session cookies.

The launcher applies a restrictive file-creation mask, sets the pilot data
directory and database parent to owner-only access, and refuses database paths
outside that store or a symlinked database file. `pilot_operator.py` applies the
same restrictive mask. The live SQLite database, uploaded PDFs and report
exports are not encrypted by the application. The backup command writes a
passphrase-encrypted, authenticated archive with owner-only file permissions.
This does not verify device or destination-volume encryption, approve an
off-device provider, or set a backup schedule or expiry. Local file permissions
are not a substitute for those controls; keep client records closed until the
storage and recovery decisions are approved.

Financial statement extraction is local by default in the private pilot. The
launcher clears an inherited OpenAI key unless
`ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED=true` is explicitly set. With that
opt-in and a configured key, up to 60,000 characters of extracted statement
text may be sent to OpenAI for structured extraction. The admin Settings page
shows whether the active process sends statement text to OpenAI. Do not enable
provider extraction until the client has been told and has approved that data
flow; restart the backend after changing the setting. Evidence-mode report
generation does not itself enable provider-based statement extraction.

## 3. Receive and prepare the files

Create a client folder in the approved secure channel; record client authority,
intended use/recipient, files received and agreed scope. Keep originals unchanged.
Record any document password separately through the agreed channel. Obtain a
readable copy rather than stripping signatures or altering accountant statements.

Use “Prepare a valuation” in /admin/pilot. Upload complete statements together.
Check every selected year and all material source lines. Pay particular attention
to debt, cash, shareholder accounts, expenses and tax: an unmapped line is not a
zero balance. Confirm mappings only when the source supports them. Resolve
restatements/overlaps explicitly, using the appropriate accountant version.

Tie revenue, EBITDA/earnings, cash, all borrowings, assets and liabilities to the
source statements. Check period, units, sign, entity and balance-sheet date.
Review the assumptions and owner inputs; missing private facts remain unknown.
Never mark a review checkbox solely because extraction or model generation passed.

## 4. Invoice and reconcile outside AccountIQ

The paid valuation Checkout and signed-webhook path now exists in the codebase,
but it is closed by default and is not part of this private pilot. Keep
`ACCOUNTIQ_PAYMENTS_ENABLED=false`; leave the Stripe keys, approved price,
public app URL and terms settings unset. Checkout remains closed unless all are
supplied explicitly. Do not enable it until the entity, fee and GST treatment,
timing, cancellation/refund terms and terms document are approved.

If the separate paid product is approved later, test it with an isolated Stripe
sandbox and non-production deployment first. Set the approved integer price in
cents on the server; the customer cannot submit an amount. Checkout requires a
public HTTPS terms URL/version and terms acceptance. Verify the Stripe webhook
endpoint and its signing secret. A signed and amount-matched payment queues the
report for human review; it does not deliver it. Do not use the private-pilot
database or client documents for sandbox testing.

Prefer the business's existing invoice/bank-payment process or an already approved
hosted payment link. Do not open a new processor account merely for two pilots.
After commercial approval, create an invoice for the correct legal entity, client,
scope, currency, approved price/tax treatment and agreed payment terms. Use a unique
reference, e.g. AIQ-PILOT-001, and associate it with the report ID in the private log.

William must issue/send the invoice or explicitly authorise that action. If using
an existing hosted link, verify its merchant identity, amount/currency, tax display,
description, terms and success/cancellation behaviour before sending it. The
private pilot uses no AccountIQ checkout; it records no payment from a client
screenshot or uploaded receipt.

Check the actual bank statement or processor settlement record, not just a client
screenshot. Match payer, invoice reference, settled amount and currency, and note
fees, outstanding amounts, refunds or disputes in the accounting system. Record
only a fully reconciled manual payment in /admin/pilot, using the actual invoice
total in NZD and a meaningful evidence note. GST is not calculated by AccountIQ. Record a
waiver only with explicit authority and a reason; synthetic tests always use a
clearly labelled zero-fee waiver. A payment record does not release the report.

If payment is reversed after release, place the report on hold and resolve the
accounting/client issue manually. Holding prevents new downloads; it cannot recall
a file already delivered. No paid state is inferred from an uploaded receipt.

## 5. Review the exact report and release it

Open the operator HTML and watermarked PDF in /admin/pilot. Review the entire PDF,
including the cover, source tables, financial schedules, assumptions, sensitivity,
valuation conclusion, evidence limitations and dates. A wide gap between DCF and
the multiple cross-check requires explanation, not automatic averaging or a claim
that the higher result is achievable. The model does not replace professional
judgment. Validate market inputs separately when the engagement requires them.

Complete the client-summary fields in /admin/pilot using CLIENT-SUMMARY-TEMPLATE.md.
State what is supported, the main uncertainties and concrete next documents/actions.
Save the summary and inspect its one-page PDF preview. Keep internal reviewer
notes in the separate review note field. Editing the summary invalidates release.
Confirm the intended reliance, reviewer authority and client identity. The appointed
human reviewer must complete every checklist item and record the conclusion before
pressing “Release this reviewed version.” Automatic synthetic test releases are not
professional approvals and may not be reused for real clients.

Approval binds the stored report, research, company name, report type/date, intake and
saved client summary. Previously released pilot reports without a bound summary
must be reviewed and released again. Regeneration
or changed inputs invalidates release; changed payment records also require release
again. Regular HTML/PDF routes and the released operator download enforce this
server-side, independently of the current pilot-mode setting. Existing unflagged
historical reports retain their previous behaviour; use new pilot reports for all
pilot engagements. Admin previews are deliberately separate and watermarked.
Downloads render the same database snapshot that passed approval, with a separate
file for each approved response. A hold cannot recall an already-authorised response
in flight or a file the recipient has already saved.

## 6. Deliver, record and learn

Download the released handoff ZIP to obtain the report and client summary from the
same approved snapshot. Check the included file list and SHA-256 checksums
against the PDFs before delivery. Individual PDF downloads are also available. The ZIP is
not encrypted. Verify the recipient and agreed secure delivery channel, include
both files, and arrange the review conversation. William
must send it himself or explicitly authorise sending. AccountIQ sends no pilot email,
even on release. Record actual delivery recipient/channel/date and follow-up in the
operator history only after delivery has happened. Avoid unnecessary personal details.

To check the downloaded ZIP locally without extracting it, run

```bash
venv/bin/python scripts/verify_pilot_handoff.py /path/to/accountiq-handoff-123.zip --report-id 123
```

Use the report ID shown in the released operator record. The command checks the
report ID, PDF filenames and SHA-256 checksums. A matching checksum
confirms consistency with the included manifest. Confirm the recipient and
approved report version separately.

Log time spent on intake, correction, analysis, professional review, delivery and
rework; actual fee/tax/processor costs; client usefulness rating and requested changes.
Ask whether the report clarified a decision and which parts were confusing. Record
these observations in the private engagement log, not as public testimonials without
permission. One useful pilot is evidence, not proof of repeatable demand.

## 7. Back up and restore

For a local fictional recovery rehearsal, run the following from the project root.
It generates fresh synthetic statements and reports, encrypts and restores the
workspace in temporary storage, checks source hashes and approved fingerprints,
and renders the restored valuation, client summary and credit paper. It removes
the temporary store on normal exit. This exercise does not verify an approved
off-device backup provider or hosted recovery.

```bash
venv/bin/python scripts/verify_pilot_recovery_replay.py
```

Pause intake and report generation before making a consistent SQLite online snapshot.
The script packages `accountiq.db`, source PDFs, report exports and the erasure audit
log into one authenticated encrypted file. It writes no plaintext database staging
file and refuses to overwrite an existing destination. Use a new `.aqb` filename in
an existing restricted backup folder outside the active data directory:

```bash
venv/bin/python scripts/pilot_operator.py --data-dir data/pilot backup --destination /PATH/TO/PRIVATE/BACKUPS/accountiq-pilot-2026-11-28.aqb
```

For a nested database, include `--db-path /ABSOLUTE/PILOT/DATA/PATH/db/accountiq.db`
after the script path on the backup and restore commands; restore refuses a
database-path mismatch with the manifest.

Enter a unique passphrase of at least 24 characters when prompted, then repeat it.
Use a randomly generated multiword passphrase and store it separately from the
backup, in the approved business password manager. The passphrase is never included
in the command line. Losing it makes the backup unrecoverable. The archive uses
Scrypt key derivation and AES-256-GCM authentication; restore verifies authentication,
each file's SHA-256 hash and SQLite integrity before installing any files. The
backup file is owner-only (`0600`); restored files are owner-only and directories
are `0700`/`0600` regardless of their original mode.

Backup and restore also compare each uploaded statement with its recorded upload
SHA-256 when available. A mismatch stops the operation. Older documents without
a recorded upload hash cannot be checked against their original upload this way.
Investigate a mismatch before retrying and preserve the affected files.

Store a copy in an approved encrypted off-device location with restricted named
access, then read that copy back to the operator's machine or mount the approved
location securely. Verify the actual read-back file with the command below.
Choose an existing operator-owned directory with permissions `0700` on an
approved encrypted volume, outside the live pilot store. The command briefly
writes decrypted material there, checks authentication, hashes, SQLite integrity
and recorded upload hashes and stored source paths, then removes the temporary files. It never installs a
store. After an interrupted run, inspect the scratch directory for
`.accountiq-verify-*` remnants and handle them under the approved data policy.

```bash
venv/bin/python scripts/pilot_operator.py --data-dir data/pilot verify-backup --source /PATH/TO/READ-BACK/accountiq-pilot.aqb --scratch-dir /PATH/TO/PRIVATE/ENCRYPTED/SCRATCH
```

Enter the backup passphrase when prompted. A successful check confirms the
archive can be read and validated on that machine. It does not establish that
the off-device provider, device encryption or recovery time has been approved.
Perform a separate restore to an isolated empty location as described below.
Keep a second independent copy if the approved retention plan requires it. The local command cannot approve or
verify a cloud backup provider, schedule backups, manage backup expiry or replace
device encryption. Choose a backup schedule and expiry under the signed engagement
and retention terms before accepting client records.

For recovery, stop both servers and preserve the damaged store under another name
for investigation. Restore to an absent or empty pilot data directory, including
a new location on a replacement machine. The operator must explicitly confirm the
chosen target. The authenticated manifest records the source root and database's
relative path; use the same relative `--db-path` for a nested database:

```bash
venv/bin/python scripts/pilot_operator.py --data-dir /PATH/TO/RECOVERY/pilot restore --source /PATH/TO/PRIVATE/BACKUPS/accountiq-pilot-2026-11-28.aqb --confirm-data-dir /PATH/TO/RECOVERY/pilot
```

Enter the passphrase when prompted. The tool authenticates the complete encrypted
archive before inspecting it, rejects unsafe paths and links, verifies file hashes
and checks SQLite integrity before restoring. When the target is a new location,
the tool checks each stored document path against the archived `pdfs/` file set and
rebases those SQLite paths to the new root. A missing or external document path
stops the restore. Legacy directories with a recorded path can be relocated too;
if the path metadata is absent, restore them at their original location because
their source root cannot be established safely. Then recheck login, source files,
report/review records and one released download locally before resuming. Do not
restore a synthetic test database over real client data. Existing plaintext backup
directories from the earlier tool version remain restorable with the same command,
but should be kept in an encrypted location and replaced with an encrypted backup
after a verified migration. Backups remain separate copies of client data and must
follow the approved retention schedule.

## 8. Retention and client erasure

The retention period and backup expiry are still owner-approved engagement
decisions. Do not accept client records until those terms and the secure backup
location are approved. This tool does not choose a retention period or erase
separate backups, downloaded reports, or files already delivered to a recipient.

When a client requests deletion or an approved retention date arrives, stop the
backend and frontend first. Preview the company record and its stored files:

```bash
venv/bin/python scripts/pilot_operator.py erase-company --company-id 123
```

Confirm the displayed company and counts against the engagement log. Apply only
with the exact company ID and the matching controlled reason:

```bash
venv/bin/python scripts/pilot_operator.py erase-company --company-id 123 --apply --confirm-company-id 123 --reason client_request
```

Use `retention_expired` for an approved retention event or `test_cleanup` for
fictional test data. The command removes that company's active database rows,
source PDFs, cached report PDFs, identifiable company drafts, source-linked
classification confirmations and unshared learned labels. It refuses unexpected
cross-company document links, unsafe file paths and a non-empty temporary upload
folder. It leaves a minimal `data/pilot/erasure-log.jsonl` audit record containing
the company ID, reason, time and removal counts; the audit log is not a content
backup. Newly learned shared labels record their source document so erasure can
remove only the target company's contribution. A shared label remains while
another retained document uses it. Confirmed mappings are removed only when
their source document belongs to the company being erased; mappings sourced to
another retained company are preserved. The preview reports same-user mappings
whose statement and label match but have no source-document link. If any exist,
apply stops until the operator resolves them; the tool cannot infer which
company supplied the label. Use `--delete-unlinked-mappings` only after deciding that removing
these reusable account-level rules is acceptable. This deletes the mapping rule,
not another company's statements or reports, and the removal count is recorded
in the erasure audit log. Other companies may need to reconfirm those labels on
future uploads.

If the command refuses, resolve the stated path or data-link issue before trying
again. Do not manually delete database rows to bypass its checks. Make a new
verified backup after the approved erasure, and expire older backups under the
approved schedule. The tool does not guarantee forensic sanitisation of storage
media.
