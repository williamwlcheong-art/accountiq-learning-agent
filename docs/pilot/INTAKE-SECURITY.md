# Financial statement intake checks

The two upload routes validate file signatures and Office container structure
before creating records. Office checks bound archive member count, expanded
size and large-member compression ratios. Macro projects are rejected in
XLSX and DOCX files. XLSM remains supported for data extraction. These checks
do not establish that a file is safe to open.

In production, uploads require both `ACCOUNTIQ_INTAKE_APPROVED=true` and
an absolute `ACCOUNTIQ_CLAMD_SOCKET` path. Every file in a batch must receive
an explicit clean ClamD response before any business or document is created.
An unavailable scanner or unexpected response returns a temporary error.
A detected file is rejected. Public registration remains closed in pilot mode.
Local development and test uploads run without scanning unless a socket is set.

## Operator verification

Approval means the responsible operator has separately approved the intake
channel, access, privacy notice, retention, backup and delivery arrangements.
The setting records a deployment decision and cannot establish those controls.

Run the local protocol check against the intended scanner socket

```bash
venv/bin/python scripts/verify_intake_scanner.py --socket /absolute/path/to/clamd.sock
```

The command checks the ClamAV version response, a clean synthetic stream and
the standard EICAR test signature. A failure exits with a nonzero status.
The JSON result records the scanner version and check time. The test signature
is assembled in memory and no client files are read. A passing result does not
verify signature freshness, configuration limits, socket permissions or
approval of the intake channel.

- Run a maintained ClamD service on a permission-restricted Unix socket.
  Keep signatures current and monitor scanner availability and update failures.
- Configure stream, file, archive and recursion limits to cover accepted
  documents. Verify that over-limit scans fail closed with the deployed
  configuration. Review ClamD's limit-alert settings.
- Test clean files, the standard EICAR test file, an unavailable daemon and
  over-limit archives in an isolated environment. Review the actual logs and
  scanner database version. A clean scan cannot guarantee absence of malware.
- Restrict access to the application volume and scanner socket. Review file
  extraction isolation, transport security, incident response and backups
  before accepting customer records. Keep original documents away from
  unmanaged desktop applications.

The integration uses ClamD's local INSTREAM protocol. See the
[ClamAV protocol documentation](https://docs.clamav.net/manual/Usage/ClamdProtocol.html)
and [scanning guidance](https://docs.clamav.net/manual/Usage/Scanning.html).

The automated tests use a simulated scanner. A real deployed ClamD service,
its signatures and operational controls still require verification.
