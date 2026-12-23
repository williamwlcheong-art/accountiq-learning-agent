import struct
import os
import socket
import tempfile
import threading
from pathlib import Path

import pytest

from scripts import verify_intake_scanner as verifier


def test_scanner_verifier_checks_version_and_exact_streams(monkeypatch):
    sent = []
    replies = iter((
        b"ClamAV 1.4.0/12345/test\0",
        b"stream: OK\0",
        b"stream: Win.Test.EICAR_HDB-1 FOUND\0",
    ))

    class Connection:
        def __init__(self, *_args):
            self.sent = bytearray()
            sent.append(self.sent)

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def settimeout(self, _timeout):
            pass

        def connect(self, path):
            assert path == "/fictional/clamd.sock"

        def sendall(self, data):
            self.sent.extend(data)

        def recv(self, _size):
            return next(replies)

    monkeypatch.setattr(Path, "is_socket", lambda _: True)
    monkeypatch.setattr(verifier.socket, "socket", Connection)
    result = verifier.verify_scanner("/fictional/clamd.sock")
    assert result["clean_test"] == result["eicar_test"] == "passed"
    assert sent[0] == b"zVERSION\0"
    for request, payload in zip(sent[1:], (b"AccountIQ fictional clean intake check\n", verifier.EICAR)):
        assert request == b"zINSTREAM\0" + struct.pack(">I", len(payload)) + payload + struct.pack(">I", 0)
    assert len(verifier.EICAR) == 68


@pytest.mark.parametrize("response", ["clean", "other_detection", "unavailable"])
def test_scanner_verifier_rejects_unconfirmed_eicar(monkeypatch, response):
    monkeypatch.setattr(Path, "is_socket", lambda _: True)
    monkeypatch.setattr(verifier, "scanner_version", lambda _: "ClamAV test")
    calls = []

    def scan(source, _path):
        calls.append(source.read())
        if len(calls) == 2:
            if response == "other_detection":
                raise verifier.UploadScanDetected("Heuristics.Limits.Exceeded")
            if response == "unavailable":
                raise verifier.UploadScanUnavailable()

    monkeypatch.setattr(verifier, "scan_financial_file", scan)
    with pytest.raises((ValueError, verifier.UploadScanUnavailable)):
        verifier.verify_scanner("/fictional/clamd.sock")


def test_scanner_verifier_rejects_non_socket_paths(tmp_path):
    for path in ("relative.sock", str(tmp_path / "missing.sock")):
        with pytest.raises(ValueError, match="absolute path"):
            verifier.verify_scanner(path)


@pytest.mark.skipif(os.getenv("ACCOUNTIQ_TEST_UNIX_SCANNER") != "true",
                    reason="Unix socket integration requires local socket permission")
def test_scanner_verifier_over_unix_socket():
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="aiq-check-") as directory:
        path = str(Path(directory) / "scanner.sock")
        received, errors = [], []
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.bind(path)
            server.listen(3)
            server.settimeout(5)

            def exact(connection, size):
                result = b""
                while len(result) < size:
                    chunk = connection.recv(size - len(result))
                    if not chunk:
                        raise EOFError()
                    result += chunk
                return result

            def serve():
                try:
                    for command, reply in (
                        (b"zVERSION\0", b"ClamAV 1.4.0/12345/test\0"),
                        (b"zINSTREAM\0", b"stream: OK\0"),
                        (b"zINSTREAM\0", b"stream: Win.Test.EICAR_HDB-1 FOUND\0"),
                    ):
                        connection, _ = server.accept()
                        with connection:
                            connection.settimeout(5)
                            assert exact(connection, len(command)) == command
                            if command == b"zINSTREAM\0":
                                body = bytearray()
                                while size := struct.unpack(">I", exact(connection, 4))[0]:
                                    body.extend(exact(connection, size))
                                received.append(bytes(body))
                            connection.sendall(reply)
                except Exception as exc:
                    errors.append(exc)

            worker = threading.Thread(target=serve, daemon=True)
            worker.start()
            result = verifier.verify_scanner(path)
            worker.join(timeout=6)
            assert not worker.is_alive() and not errors
            assert result["eicar_test"] == "passed"
            assert received == [b"AccountIQ fictional clean intake check\n", verifier.EICAR]
