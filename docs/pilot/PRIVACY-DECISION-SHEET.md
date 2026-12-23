# AccountIQ private pilot privacy and data-handling decisions

**Working owner-review draft — 27 November 2026. This is not a privacy statement, legal advice, or approval to accept client data.**

Use this sheet to settle the data-handling decisions for a proposed local,
operator-run valuation pilot. The current pilot is closed to public registration,
customer uploads, checkout and hosted access. Do not accept real client records
until the owner has recorded decisions below and obtained legal/privacy advice
where needed.

## What the current pilot implementation does

These are implementation facts to recheck immediately before each pilot:

- The pilot launcher runs the Next.js and FastAPI development services on
  loopback (`127.0.0.1`), uses a separate `data/pilot/` store, disables public
  registration, restricts pilot intake to an authenticated operator and clears
  SMTP. It is not a hosted production service.
- The local SQLite database can contain user email and a password hash, company
  details, uploaded-file metadata, extracted financial rows and source text,
  extraction logs, intake answers and drafts, retained website evidence,
  generated report content, report/review records and operator audit events.
  Original PDFs and generated files are kept under the local pilot data folder.
- The pilot uses local rule-based statement extraction by default. An explicit
  operator-only setting plus a configured key can send up to 60,000 characters
  of extracted statement text to OpenAI for structured extraction. Do not enable
  that path until provider terms, processing locations, retention, access and
  client notice/authority have been checked and approved.
- Evidence-mode research can request the business website and public URLs entered
  in the intake from the server and retain source URLs/passages with the report.
  It does not run open-web search. The private-pilot runbook says evidence-mode
  generation does not itself enable provider-based statement extraction.
- The pilot launcher applies a restrictive file-creation mask and owner-only
  permissions to the pilot directory. The application does not encrypt the
  database or PDFs itself. Device encryption has not been verified. The backup
  archive is encrypted with a passphrase-derived key and authenticated before
  restore. The script does not establish provider-level or volume encryption;
  no off-device destination is approved or verified.
- An operator tool and an exact-name-confirmed account-workspace flow can erase
  one company's active records and files, while retaining a minimal erasure
  audit entry. The user flow is disabled for non-admins during the closed
  operator-only pilot and blocks processing work and paid or released reports.
  Neither path erases separate backups, reports already downloaded or
  delivered, or copies held by a client/adviser; neither provides forensic
  sanitisation. No automatic retention period or backup expiry is configured.
- The public contact link is a `mailto:` draft link. The currently configured
  address is for local testing only; it is not an email service and no message
  is sent by the app. A `NEXT_PUBLIC_` address becomes public in a deployment,
  so remove or replace the test value before publishing.

## Decisions to record before handling client records

| Decision | Owner record required |
|---|---|
| Responsible entity and privacy contact | Legal entity name and address, accountable privacy officer/contact, and the party responsible for each collection, use, disclosure, correction request and breach response. Do not assume the product name is the contracting entity. |
| Purpose and authority | Exact service purpose, intended recipients and reliance; confirm the client/adviser has authority to provide each record and that each collection/use is lawful. Minimise unrelated personal information where practical. |
| Privacy notice | Approve a client-facing notice explaining what is collected, why, who receives it, whether providing it is optional or required, consequences of not providing it, and access/correction rights. Add a separate route for information collected indirectly. |
| Personal information in supplied records | Decide how to identify and handle information about owners, employees, customers, guarantors and other individuals in company records. Since 1 May 2026, IPP 3A generally requires reasonable steps to notify an individual when their personal information is collected indirectly, unless an exception applies. Obtain advice on lawful collection, notices and any applicable exception before relying on it. |
| Intake and permitted access | Name the approved business-controlled intake channel, authorised recipients, operator devices/accounts, reviewer access and secure report-delivery method. No public upload link, personal file share or unsecured email attachment is approved by this sheet. |
| Providers and processing locations | Maintain a current list of hosting, storage, email, AI, analytics and other providers; what information each receives; whether it uses data for its own purposes; where it and its subprocessors process/store data; contract safeguards; and breach-notice obligations. Check Privacy Act section 11 and IPP 12 applicability for each flow, including any overseas processing, with appropriate advice. |
| Security | Verify full-disk encryption, device access controls, patching, malware protection, secret handling, physical security, access logging and recovery arrangements. Restrictive file permissions are not a substitute for encryption or operational controls. |
| Retention and deletion | Approve separate periods and triggers for source files, extracted data, reports, engagement correspondence, accounting/professional records and backups. Check any legal, tax, contractual and professional recordkeeping requirements. **No retention duration is proposed here.** Document how deletion is carried out, verified and recorded, including backup expiry and delivered copies. |
| Backups and restoration | Approve a business-controlled off-device destination, named access, backup frequency, retention/expiry, restore testing and incident contact. The current script encrypts each archive, but does not establish provider-level or volume encryption for its destination. |
| Incidents and requests | Name who receives access/correction/deletion requests and security reports, how to contain and assess incidents, who can make notification decisions, and who provides after-hours cover. Record provider escalation times in contracts. |
| Commercial and user terms | Approve confidentiality, service scope, adviser/client responsibilities, report limitations, authorised recipients, reliance and cancellation terms, and how client questions or complaints are handled. |
| Public contact | Keep the configured enquiry email as a local test value. Choose an address intended for publication before any public deployment and verify the destination after the production build. |

The owner should complete each row with a named decision, date and evidence or
contract reference. Until that is done, the row remains open. A privacy notice
must describe the actual deployed data flow; this draft is not suitable for
publication as-is.

## Official New Zealand guidance to review

- [IPP 3 — direct collection notice](https://www.privacy.org.nz/privacy-principles/3/): reasonable steps to tell people why information is collected, who receives it, whether supply is optional or required, and the consequences of not providing it.
- [IPP 3A — indirect collection guidance](https://www.privacy.org.nz/resources-and-learning/a-z-topics/ipp3a/): effective 1 May 2026; generally requires reasonable steps to tell an individual when information about them is collected from someone else, subject to exceptions. It does not itself establish that a particular collection is lawful.
- [IPP 5 — security safeguards](https://www.privacy.org.nz/privacy-principles/5/): safeguards reasonable in the circumstances against loss, unauthorised access/use/disclosure and other misuse.
- [IPP 9 — retention](https://www.privacy.org.nz/privacy-principles/9/): do not keep personal information longer than required for the purposes for which it may lawfully be used.
- [IPP 12 — disclosure outside New Zealand](https://www.privacy.org.nz/privacy-principles/12/): rules for disclosure of personal information to a foreign person or entity; determine whether it applies to each provider arrangement and whether adequate safeguards or express authorisation are required.
- [OPC guidance on third-party providers](https://www.privacy.org.nz/resources-and-learning/a-z-topics/working-with-third-party-providers/): an organisation remains responsible for information a provider stores/processes on its behalf; check security, access/correction support, breach escalation, provider use, subprocessors and deletion terms.
- [OPC breach management](https://www.privacy.org.nz/responsibilities/poupou-matatapu-doing-privacy-well/breach-management/): a notifiable breach is one that has caused or is likely to cause serious harm. The Act requires notification as soon as practicable; OPC says it expects notification within 72 hours of awareness. Affected people must also be notified unless an exception applies.

### Review status

- Owner decisions: **open**
- Privacy/legal review: **required before client intake**
- Hosted security and provider due diligence: **not completed**
- Approved retention and encrypted backup: **not established**
- Public privacy notice: **draft prepared in `PRIVACY-NOTICE-DRAFT.md`; owner/privacy/legal approval remains open**
