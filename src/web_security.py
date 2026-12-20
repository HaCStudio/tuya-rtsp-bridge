"""Home Assistant ingress boundary and authenticated local worker API."""
from __future__ import annotations

import hmac
import os
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

SUPERVISOR_IP = "172.30.32.2"
TOKEN_HEADER = "X-Tuya-Internal-Token"


def ingress_enabled() -> bool:
    return os.environ.get("TUYA_BRIDGE_HA_INGRESS") == "1"


def request_allowed(peer: str, method: str, path: str, headers) -> bool:
    if not ingress_enabled():
        return True
    # Trust the socket peer, never a client-controlled forwarding header.
    if peer == SUPERVISOR_IP:
        return True
    if peer != "127.0.0.1":
        return False
    # Background workers need only these two endpoints; loopback alone is
    # not authentication when the add-on shares the host network namespace.
    if (method, urlsplit(path).path) not in {
        ("GET", "/api/state"),
        ("POST", "/api/rtsp/start"),
    }:
        return False
    token = os.environ.get("TUYA_BRIDGE_INTERNAL_TOKEN", "")
    supplied = headers.get(TOKEN_HEADER, "")
    return bool(token) and hmac.compare_digest(
        token.encode("utf-8"), supplied.encode("utf-8")
    )


class IngressGuard:
    """Apply the access check before dispatching any HTTP method or asset."""

    def parse_request(self) -> bool:
        if not super().parse_request():
            return False
        if not request_allowed(
            self.client_address[0], self.command, self.path, self.headers
        ):
            self.send_error(403, "Forbidden")
            return False
        if ingress_enabled() and self.command == "POST":
            # Prevent cross-origin HTML forms from invoking management actions.
            if self.headers.get_content_type() != "application/json":
                self.send_error(415, "JSON required")
                return False
        return True


def local_api_request(path: str, *, data: bytes | None = None, timeout: int = 5):
    """Internal-only worker calls, bypassing any configured HTTP proxy."""
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if ingress_enabled():
        token = os.environ.get("TUYA_BRIDGE_INTERNAL_TOKEN")
        if not token:
            raise RuntimeError("Missing internal API credential")
        headers[TOKEN_HEADER] = token
    req = Request("http://127.0.0.1:8787" + path, data=data, headers=headers)
    return build_opener(ProxyHandler({})).open(req, timeout=timeout)
