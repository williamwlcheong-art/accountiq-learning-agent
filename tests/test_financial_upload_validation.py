import io
import os
import socket
import struct
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import aiosqlite
import pytest

import financial_upload_validation as validation
from test_upload_auto import _register_admin
import main as main_module


def archive(names, contents=b"fictional"):
    data = io.BytesIO()
    with ZipFile(data, "w", ZIP_DEFLATED) as output:
        for name in names:
            output.writestr(name, contents)
    data.seek(0)
    return data


@pytest.mark.parametrize("suffix,required", [
    (".xlsx", "xl/workbook.xml"), (".xlsm", "xl/workbook.xml"), (".docx", "word/document.xml"),
])
def test_valid_office_container_is_rewound(suffix, required):
    data = archive(["[Content_Types].xml", required])
    data.seek(3)
    validation.validate_financial_file_format(data, suffix)
    assert data.tell() == 0


@pytest.mark.parametrize("suffix,data", [
    (".pdf", b"MZ executable"), (".xls", b"%PDF-1.4"),
    (".xlsx", b"PK\x03\x04damaged"), (".docx", b"%PDF-1.4"),
])
def test_mismatched_or_damaged_files_are_rejected_and_rewound(suffix, data):
    source = io.BytesIO(data)
    with pytest.raises(ValueError):
        validation.validate_financial_file_format(source, suffix)
    assert source.tell() == 0


@pytest.mark.parametrize("extra", [
    "../outside", "/absolute", "xl\\outside", "xl/vbaProject.bin",
])
def test_unsafe_office_members_are_rejected(extra):
    data = archive(["[Content_Types].xml", "xl/workbook.xml", extra])
    with pytest.raises(ValueError):
        validation.validate_financial_file_format(data, ".xlsx")
    assert data.tell() == 0


def test_wrong_office_container_and_expansion_limits(monkeypatch):
    with pytest.raises(ValueError, match="selected document type"):
        validation.validate_financial_file_format(archive(["[Content_Types].xml", "word/document.xml"]), ".xlsx")
    monkeypatch.setattr(validation, "MAX_EXPANDED_BYTES", 15)
    with pytest.raises(ValueError, match="size limits"):
        validation.validate_financial_file_format(archive(["[Content_Types].xml", "xl/workbook.xml"]), ".xlsx")
    monkeypatch.setattr(validation, "MAX_EXPANDED_BYTES", 1000)
    monkeypatch.setattr(validation, "MAX_ARCHIVE_MEMBERS", 1)
    with pytest.raises(ValueError, match="too many"):
        validation.validate_financial_file_format(archive(["[Content_Types].xml", "xl/workbook.xml"]), ".xlsx")


def test_large_compression_ratio_is_rejected(monkeypatch):
    monkeypatch.setattr(validation, "LARGE_MEMBER_BYTES", 10)
    monkeypatch.setattr(validation, "MAX_LARGE_MEMBER_RATIO", 2)
    with pytest.raises(ValueError, match="size limits"):
        validation.validate_financial_file_format(
            archive(["[Content_Types].xml", "xl/workbook.xml"], b"0" * 1000), ".xlsx"
        )


@pytest.mark.asyncio
async def test_wizard_rejects_entire_mislabelled_batch_before_storage(client, fresh_all_db, tmp_path, monkeypatch):
    monkeypatch.setattr(main_module, "PDF_DIR", tmp_path)
    await client.post("/auth/register", data={"email": "format-batch@example.com", "password": "password123"})
    response = await client.post("/wizard/upload", data={"business_name": "Fictional Format Ltd"}, files=[
        ("files", ("valid.pdf", b"%PDF-1.4 fictional", "application/pdf")),
        ("files", ("disguised.xlsx", b"%PDF-1.4 fictional", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
    ])
    assert response.status_code == 400
    assert "disguised.xlsx" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        for table in ("companies", "documents"):
            async with db.execute(f"SELECT COUNT(*) FROM {table}") as cursor:
                assert (await cursor.fetchone())[0] == 0
    assert not list(tmp_path.iterdir())


@pytest.mark.asyncio
async def test_legacy_excel_batch_is_rejected_with_conversion_guidance(client, fresh_all_db, tmp_path, monkeypatch):
    monkeypatch.setattr(main_module, "PDF_DIR", tmp_path)
    await client.post("/auth/register", data={"email": "legacy-format@example.invalid", "password": "password123"})
    response = await client.post("/wizard/upload", data={"business_name": "Fictional Format Ltd"}, files=[
        ("files", ("valid.pdf", b"%PDF-1.4 fictional", "application/pdf")),
        ("files", ("old.xls", bytes.fromhex("d0cf11e0a1b11ae1"), "application/vnd.ms-excel")),
    ])
    assert response.status_code == 400
    assert "old.xls" in response.json()["detail"] and ".xlsx" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        for table in ("companies", "documents"):
            async with db.execute(f"SELECT COUNT(*) FROM {table}") as cursor:
                assert (await cursor.fetchone())[0] == 0
    assert not list(tmp_path.iterdir())


@pytest.mark.asyncio
async def test_admin_upload_rejects_disguised_file(client, fresh_all_db):
    await _register_admin(client, "format-admin@example.com")
    response = await client.post("/documents/upload", data={"company_name": "Fictional Format Ltd"},
                                 files={"file": ("disguised.pdf", b"not a PDF", "application/pdf")})
    assert response.status_code == 400
    assert "contents do not match a PDF" in response.json()["detail"]


@contextmanager
def real_scanner_server(replies):
    """A disposable Unix-socket ClamD protocol peer for optional integration tests."""
    with tempfile.TemporaryDirectory(prefix="aiq-scan-", dir="/tmp") as directory:
        path = str(Path(directory) / "clamd.sock")
        received, errors = [], []
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.bind(path)
            server.listen(4)
            server.settimeout(5)

            def exact(connection, count):
                data = b""
                while len(data) < count:
                    chunk = connection.recv(count - len(data))
                    if not chunk:
                        raise EOFError()
                    data += chunk
                return data

            def serve():
                try:
                    for reply in replies:
                        connection, _ = server.accept()
                        with connection:
                            connection.settimeout(5)
                            assert exact(connection, 10) == b"zINSTREAM\0"
                            body = bytearray()
                            while True:
                                size = struct.unpack(">I", exact(connection, 4))[0]
                                if not size:
                                    break
                                body.extend(exact(connection, size))
                            received.append(bytes(body))
                            connection.sendall(reply)
                except Exception as exc:
                    errors.append(exc)

            worker = threading.Thread(target=serve, daemon=True)
            worker.start()
            try:
                yield path, received
            finally:
                worker.join(timeout=6)
                assert not worker.is_alive()
                assert not errors


@contextmanager
def scanner_server(replies, monkeypatch):
    """Exercise framing without requiring permission to bind a local socket."""
    received = []
    pending = iter(replies)

    class Peer:
        def __init__(self):
            self.sent = bytearray()
            self.reply = next(pending)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def settimeout(self, timeout):
            assert timeout > 0

        def connect(self, path):
            assert path == "/fake/clamd.sock"

        def sendall(self, data):
            self.sent.extend(data)

        def recv(self, size):
            if not self.reply:
                return b""
            assert self.sent[:10] == b"zINSTREAM\0"
            position, body = 10, bytearray()
            while True:
                length = struct.unpack(">I", self.sent[position:position + 4])[0]
                position += 4
                if length == 0:
                    break
                body.extend(self.sent[position:position + length])
                position += length
            assert position == len(self.sent)
            received.append(bytes(body))
            reply, self.reply = self.reply[:size], self.reply[size:]
            return reply

    monkeypatch.setattr(validation, "_new_scanner_socket", Peer)
    yield "/fake/clamd.sock", received


@pytest.mark.parametrize("reply,exception", [
    (b"stream: OK\0", None), (b"stream: Test-Signature FOUND\0", validation.UploadScanDetected),
    (b"stream: size limit exceeded ERROR\0", validation.UploadScanUnavailable),
    (b"unexpected\0", validation.UploadScanUnavailable), (b"stream: OK", validation.UploadScanUnavailable),
])
def test_scanner_streams_and_fails_closed(reply, exception, monkeypatch):
    data = io.BytesIO(b"%PDF-1.4 fictional statement")
    with scanner_server([reply], monkeypatch) as (path, received):
        if exception:
            with pytest.raises(exception):
                validation.scan_financial_file(data, path)
        else:
            validation.scan_financial_file(data, path)
        assert data.tell() == 0
        assert received == [data.getvalue()]


@pytest.mark.asyncio
async def test_production_intake_requires_approval_and_scanner(client, fresh_all_db, monkeypatch):
    await client.post("/auth/register", data={"email": "intake-gate@example.com", "password": "password123"})
    monkeypatch.setenv("ACCOUNTIQ_DEPLOYMENT_ENV", "production")
    monkeypatch.delenv("ACCOUNTIQ_INTAKE_APPROVED", raising=False)
    monkeypatch.delenv("ACCOUNTIQ_CLAMD_SOCKET", raising=False)
    response = await client.post("/wizard/upload", data={"business_name": "Fictional Gate Ltd"},
                                 files={"files": ("statement.pdf", b"%PDF-1.4 fictional", "application/pdf")})
    assert response.status_code == 503
    monkeypatch.setenv("ACCOUNTIQ_INTAKE_APPROVED", "true")
    monkeypatch.setenv("ACCOUNTIQ_CLAMD_SOCKET", "/tmp/nonexistent-accountiq-scanner.sock")
    response = await client.post("/wizard/upload", data={"business_name": "Fictional Gate Ltd"},
                                 files={"files": ("statement.pdf", b"%PDF-1.4 fictional", "application/pdf")})
    assert response.status_code == 503
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM companies") as cursor:
            assert (await cursor.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_scanner_detection_blocks_batch_before_storage(client, fresh_all_db, monkeypatch):
    await client.post("/auth/register", data={"email": "scan-batch@example.com", "password": "password123"})
    monkeypatch.setenv("ACCOUNTIQ_DEPLOYMENT_ENV", "production")
    monkeypatch.setenv("ACCOUNTIQ_INTAKE_APPROVED", "true")
    with scanner_server([b"stream: OK\0", b"stream: Test FOUND\0"], monkeypatch) as (path, received):
        monkeypatch.setenv("ACCOUNTIQ_CLAMD_SOCKET", path)
        response = await client.post("/wizard/upload", data={"business_name": "Fictional Scan Ltd"}, files=[
            ("files", ("first.pdf", b"%PDF-1.4 first", "application/pdf")),
            ("files", ("second.pdf", b"%PDF-1.4 second", "application/pdf")),
        ])
        assert response.status_code == 400
        assert response.json()["detail"] == (
            "second.pdf failed the security scan. Remove it from this batch and contact the operator if you need help."
        )
        assert len(received) == 2
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM documents") as cursor:
            assert (await cursor.fetchone())[0] == 0


@pytest.mark.skipif(
    os.getenv("ACCOUNTIQ_TEST_UNIX_SCANNER") != "true",
    reason="Opt-in Unix socket integration requires local socket permission",
)
def test_scanner_over_unix_socket():
    data = io.BytesIO(b"%PDF-1.4 fictional socket integration")
    with real_scanner_server([b"stream: OK\0", b"stream: Test FOUND\0"]) as (path, received):
        validation.scan_financial_file(data, path)
        with pytest.raises(validation.UploadScanDetected):
            validation.scan_financial_file(data, path)
        assert received == [data.getvalue(), data.getvalue()]
    assert data.tell() == 0


@pytest.mark.asyncio
async def test_approved_production_upload_scans_exact_bytes(client, fresh_all_db, monkeypatch, tmp_path):
    monkeypatch.setattr(main_module, "PDF_DIR", tmp_path)
    await client.post("/auth/register", data={"email": "scan-clean@example.com", "password": "password123"})
    monkeypatch.setenv("ACCOUNTIQ_DEPLOYMENT_ENV", "production")
    monkeypatch.setenv("ACCOUNTIQ_INTAKE_APPROVED", "true")
    content = b"%PDF-1.4 fictional clean statement"
    with scanner_server([b"stream: OK\0"], monkeypatch) as (path, received):
        monkeypatch.setenv("ACCOUNTIQ_CLAMD_SOCKET", path)
        response = await client.post("/wizard/upload", data={"business_name": "Fictional Clean Ltd"},
                                     files={"files": ("statement.pdf", content, "application/pdf")})
        assert response.status_code == 201, response.text
        assert received == [content]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM documents") as cursor:
            assert (await cursor.fetchone())[0] == 1


def test_scanner_overload_fails_closed(monkeypatch):
    class Full:
        def acquire(self, blocking):
            assert blocking is False
            return False
    monkeypatch.setattr(validation, "_SCAN_SLOTS", Full())
    with pytest.raises(validation.UploadScanUnavailable):
        validation.scan_financial_file(io.BytesIO(b"fictional"), "/fake/clamd.sock")
