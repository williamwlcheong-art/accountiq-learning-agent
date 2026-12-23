"""Check the configured local ClamD protocol without storing client files."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import socket
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from financial_upload_validation import UploadScanDetected, UploadScanUnavailable, scan_financial_file

# The standard inert antivirus test signature, assembled only in memory.
EICAR = (b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$"
         b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*")


def scanner_version(path: str) -> str:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(10)
        connection.connect(path)
        connection.sendall(b"zVERSION\0")
        reply = bytearray()
        while b"\0" not in reply:
            chunk = connection.recv(4096)
            if not chunk or len(reply) + len(chunk) > 8192:
                raise ValueError("The scanner returned an invalid version response.")
            reply.extend(chunk)
    record, _, trailing = bytes(reply).partition(b"\0")
    if trailing or not record.startswith(b"ClamAV ") or not all(32 <= b < 127 for b in record):
        raise ValueError("The scanner did not identify itself as ClamAV.")
    return record.decode("ascii")


def verify_scanner(path: str) -> dict:
    socket_path = Path(path)
    if not socket_path.is_absolute() or not socket_path.is_socket():
        raise ValueError("Provide an absolute path to a local Unix socket.")
    version = scanner_version(path)
    try:
        scan_financial_file(io.BytesIO(b"AccountIQ fictional clean intake check\n"), path)
    except UploadScanDetected:
        raise ValueError("The scanner rejected the clean test payload.") from None
    try:
        scan_financial_file(io.BytesIO(EICAR), path)
    except UploadScanDetected as exc:
        if "eicar" not in str(exc).casefold():
            raise ValueError("The scanner returned a detection other than the EICAR test signature.") from None
    else:
        raise ValueError("The scanner did not detect the EICAR test signature.")
    return {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "scanner_version": version,
        "clean_test": "passed",
        "eicar_test": "passed",
        "remaining_checks": [
            "Verify signature updates and monitor failures.",
            "Verify deployed stream, file, archive and recursion limits alert or fail closed.",
            "Review socket access, storage, retention and operator approval.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", default=os.environ.get("ACCOUNTIQ_CLAMD_SOCKET", ""),
                        help="Absolute ClamD Unix socket path, or ACCOUNTIQ_CLAMD_SOCKET")
    args = parser.parse_args()
    try:
        result = verify_scanner(args.socket)
    except (ValueError, OSError, UploadScanUnavailable) as exc:
        print(f"Scanner verification failed: {str(exc) or 'scanner unavailable'}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
