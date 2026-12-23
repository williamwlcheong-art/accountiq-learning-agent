"""Loopback-only proxy for the pilot configuration browser regression."""

import argparse
import re
import time
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


def make_handler(backend_port: int):
    class PilotConfigTestHandler(BaseHTTPRequestHandler):
        mode = "normal"

        def handle_request(self):
            path = urlsplit(self.path).path
            length = int(self.headers.get("Content-Length", 0))
            if length < 0 or length > 100_000_000:
                self.send_error(413)
                return
            body = self.rfile.read(length)
            if path == "/__test_control" and self.command == "POST":
                mode = body.decode("utf-8", errors="replace")
                if mode not in ("normal", "unavailable", "malformed", "report_unavailable", "report_stall", "auth_unavailable"):
                    self.send_error(400)
                    return
                type(self).mode = mode
                self.send_response(204)
                self.end_headers()
                return
            if self.mode == "report_unavailable" and re.fullmatch(r"/wizard/report/\d+/status", path):
                self.send_error(503)
                return
            if self.mode == "report_stall" and re.fullmatch(r"/wizard/report/\d+/status", path):
                time.sleep(25)
                try:
                    self.send_error(503)
                except OSError:
                    pass
                return
            if self.mode == "auth_unavailable" and path == "/auth/me":
                self.send_error(503)
                return
            if path == "/pilot/config" and self.mode in ("unavailable", "malformed"):
                self.send_response(503 if self.mode == "unavailable" else 200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")
                return
            connection = HTTPConnection("127.0.0.1", backend_port, timeout=60)
            try:
                headers = {key: value for key, value in self.headers.items()
                           if key.lower() not in ("host", "connection")}
                connection.request(self.command, self.path, body=body, headers=headers)
                response = connection.getresponse()
                data = response.read()
                self.send_response(response.status)
                for key, value in response.getheaders():
                    if key.lower() not in ("connection", "transfer-encoding", "content-length"):
                        self.send_header(key, value)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                self.send_error(503)
            finally:
                connection.close()

        do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = handle_request

        def log_message(self, *_args):
            pass

    return PilotConfigTestHandler


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend-port", type=int, required=True)
    parser.add_argument("--listen-port", type=int, required=True)
    args = parser.parse_args()
    if not all(1024 <= port <= 65535 for port in (args.backend_port, args.listen_port)) or args.backend_port == args.listen_port:
        parser.error("Use two distinct unprivileged ports.")
    ThreadingHTTPServer(("127.0.0.1", args.listen_port), make_handler(args.backend_port)).serve_forever()
