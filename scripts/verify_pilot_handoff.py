"""Verify a downloaded AccountIQ handoff without extracting its contents."""
import argparse
import hashlib
import re
from pathlib import Path
from zipfile import BadZipFile, ZipFile

MAX_FILE_BYTES = 50 * 1024 * 1024


def verify_handoff(path: Path, expected_report_id: int | None = None) -> int:
    with ZipFile(path) as archive:
        entries = archive.infolist()
        names = [entry.filename for entry in entries]
        if len(names) != 3 or len(set(names)) != 3 or "handoff-manifest.txt" not in names:
            raise ValueError("Expected two PDFs and one handoff manifest.")
        if any(entry.file_size > MAX_FILE_BYTES or entry.flag_bits & 1 for entry in entries):
            raise ValueError("The archive contains an oversized or encrypted entry.")
        manifest_entry = archive.getinfo("handoff-manifest.txt")
        if manifest_entry.file_size > 8192:
            raise ValueError("The manifest is too large.")
        manifest = archive.read(manifest_entry).decode("utf-8")
        match = re.search(r"^Report ID: ([1-9]\d*)$", manifest, re.MULTILINE)
        if not match:
            raise ValueError("The manifest has no valid report ID.")
        report_id = int(match.group(1))
        if expected_report_id is not None and report_id != expected_report_id:
            raise ValueError("The manifest report ID differs from the expected report ID.")
        pdf_names = [f"valuation-report-{report_id}.pdf", f"client-summary-{report_id}.pdf"]
        if set(names) != {*pdf_names, "handoff-manifest.txt"}:
            raise ValueError("The PDF names do not match the report ID.")
        for name in pdf_names:
            content = archive.read(name)
            if not content.startswith(b"%PDF-"):
                raise ValueError(f"{name} is not a PDF.")
            digest = hashlib.sha256(content).hexdigest()
            if f"{name}  {digest}" not in manifest.splitlines():
                raise ValueError(f"Checksum mismatch for {name}.")
        return report_id


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--report-id", type=int, help="Expected released report ID")
    args = parser.parse_args()
    if args.report_id is not None and args.report_id < 1:
        parser.error("Report ID must be positive.")
    try:
        report_id = verify_handoff(args.archive, args.report_id)
    except (OSError, ValueError, BadZipFile, RuntimeError) as error:
        parser.exit(1, f"Verification failed: {error}\n")
    print(f"Report {report_id}: both PDF checksums match.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
