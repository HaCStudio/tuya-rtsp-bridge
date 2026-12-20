"""Regression tests for add-on ingress and local worker authorization."""
import http.client
import os
from pathlib import Path
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from web_security import IngressGuard, TOKEN_HEADER, request_allowed


class SecurityTests(unittest.TestCase):
    def test_access_boundary(self):
        with patch.dict(os.environ, {
            "TUYA_BRIDGE_HA_INGRESS": "1",
            "TUYA_BRIDGE_INTERNAL_TOKEN": "secret",
        }):
            self.assertTrue(request_allowed("172.30.32.2", "GET", "/", {}))
            self.assertFalse(request_allowed("192.168.1.10", "GET", "/api/state", {
                "X-Forwarded-For": "172.30.32.2", TOKEN_HEADER: "secret",
            }))
            self.assertFalse(request_allowed("127.0.0.1", "GET", "/api/state", {}))
            self.assertFalse(request_allowed("127.0.0.1", "GET", "/api/state", {TOKEN_HEADER: "wrong"}))
            self.assertTrue(request_allowed("127.0.0.1", "GET", "/api/state", {TOKEN_HEADER: "secret"}))
            self.assertTrue(request_allowed("127.0.0.1", "POST", "/api/rtsp/start", {TOKEN_HEADER: "secret"}))
            self.assertFalse(request_allowed("127.0.0.1", "POST", "/api/logout", {TOKEN_HEADER: "secret"}))
            self.assertFalse(request_allowed("127.0.0.1", "HEAD", "/", {TOKEN_HEADER: "secret"}))
        with patch.dict(os.environ, {"TUYA_BRIDGE_HA_INGRESS": "1", "TUYA_BRIDGE_INTERNAL_TOKEN": ""}):
            self.assertFalse(request_allowed("127.0.0.1", "GET", "/api/state", {}))
        with patch.dict(os.environ, {"TUYA_BRIDGE_HA_INGRESS": "0"}):
            self.assertTrue(request_allowed("192.168.1.10", "GET", "/", {}))

    def test_http_dispatch(self):
        class Handler(IngressGuard, BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()

            do_POST = do_GET
            do_HEAD = do_GET

        with patch.dict(os.environ, {
            "TUYA_BRIDGE_HA_INGRESS": "1",
            "TUYA_BRIDGE_INTERNAL_TOKEN": "secret",
        }), ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def request(method, path, headers={}):
                    conn = http.client.HTTPConnection(*server.server_address, timeout=2)
                    try:
                        conn.request(method, path, headers=headers)
                        response = conn.getresponse()
                        response.read()
                        return response.status
                    finally:
                        conn.close()

                self.assertEqual(request("GET", "/"), 403)
                self.assertEqual(request("HEAD", "/logo.svg"), 403)
                self.assertEqual(request("GET", "/api/state", {
                    "X-Forwarded-For": "172.30.32.2",
                }), 403)
                self.assertEqual(request("GET", "/api/state", {TOKEN_HEADER: "secret"}), 200)
                self.assertEqual(request("POST", "/api/rtsp/start", {TOKEN_HEADER: "secret"}), 415)
                self.assertEqual(request("POST", "/api/rtsp/start", {
                    TOKEN_HEADER: "secret", "Content-Type": "application/json",
                }), 200)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
