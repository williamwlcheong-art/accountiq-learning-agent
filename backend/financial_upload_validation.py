"""Bounded file-format checks before financial statements enter the active store.

These checks do not scan for malware or make a document safe to open.
"""
from pathlib import PurePosixPath
from threading import BoundedSemaphore
from zipfile import BadZipFile, ZipFile

MAX_ARCHIVE_MEMBERS = 10_000
MAX_EXPANDED_BYTES = 250 * 1024 * 1024
MAX_LARGE_MEMBER_RATIO = 200
LARGE_MEMBER_BYTES = 10 * 1024 * 1024
OLE_SIGNATURE = bytes.fromhex("d0cf11e0a1b11ae1")
_SCAN_SLOTS = BoundedSemaphore(4)


def validate_financial_file_format(source, suffix: str) -> None:
    """Inspect a seekable upload without extracting files or executing content."""
    try:
        source.seek(0)
        signature = source.read(8)
        source.seek(0)
        if suffix == ".pdf":
            if not signature.startswith(b"%PDF-"):
                raise ValueError("The file contents do not match a PDF.")
            return
        if suffix == ".xls":
            if signature != OLE_SIGNATURE:
                raise ValueError("The file contents do not match a supported Excel workbook.")
            return
        required = {
            ".xlsx": "xl/workbook.xml", ".xlsm": "xl/workbook.xml", ".docx": "word/document.xml",
        }.get(suffix)
        if required is None or not signature.startswith(b"PK\x03\x04"):
            raise ValueError("The file contents do not match the selected document type.")
        try:
            with ZipFile(source) as archive:
                members = archive.infolist()
                if len(members) > MAX_ARCHIVE_MEMBERS:
                    raise ValueError("The document contains too many internal files.")
                names = set()
                expanded = 0
                for member in members:
                    name = member.filename
                    path = PurePosixPath(name)
                    if (not name or "\\" in name or path.is_absolute() or ".." in path.parts
                            or name in names or member.flag_bits & 1):
                        raise ValueError("The document contains unsupported internal files.")
                    names.add(name)
                    expanded += member.file_size
                    if expanded > MAX_EXPANDED_BYTES or (
                        member.file_size > LARGE_MEMBER_BYTES
                        and member.file_size > max(1, member.compress_size) * MAX_LARGE_MEMBER_RATIO
                    ):
                        raise ValueError("The document expands beyond the supported size limits.")
                if "[Content_Types].xml" not in names or required not in names:
                    raise ValueError("The file contents do not match the selected document type.")
                if suffix != ".xlsm" and any(name.lower().endswith("/vbaproject.bin") for name in names):
                    raise ValueError("Macro content is not supported in this document type.")
        except (BadZipFile, NotImplementedError) as exc:
            raise ValueError("The document archive is damaged or unsupported.") from exc
    finally:
        source.seek(0)


class UploadScanUnavailable(Exception):
    """The configured scanner could not establish a clean result."""


class UploadScanDetected(Exception):
    """The scanner detected content that must not enter the active store."""


def _new_scanner_socket():
    import socket
    return socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)


def scan_financial_file(source, socket_path: str) -> None:
    """Stream to a local ClamD socket. Only an explicit clean reply is accepted."""
    import struct

    if not _SCAN_SLOTS.acquire(blocking=False):
        raise UploadScanUnavailable()
    try:
        source.seek(0)
        with _new_scanner_socket() as connection:
            connection.settimeout(30)
            connection.connect(socket_path)
            connection.sendall(b"zINSTREAM\0")
            while chunk := source.read(64 * 1024):
                connection.sendall(struct.pack(">I", len(chunk)) + chunk)
            connection.sendall(struct.pack(">I", 0))
            reply = bytearray()
            while b"\0" not in reply:
                chunk = connection.recv(4096)
                if not chunk or len(reply) + len(chunk) > 8192:
                    raise UploadScanUnavailable()
                reply.extend(chunk)
            record, _, trailing = bytes(reply).partition(b"\0")
            if trailing:
                raise UploadScanUnavailable()
            if record == b"stream: OK":
                return
            if record.startswith(b"stream: ") and record.endswith(b" FOUND"):
                raise UploadScanDetected(record[8:-6].decode("ascii", errors="replace"))
            raise UploadScanUnavailable()
    except OSError as exc:
        raise UploadScanUnavailable() from exc
    finally:
        try:
            source.seek(0)
        finally:
            _SCAN_SLOTS.release()
