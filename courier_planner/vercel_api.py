"""Adapters for deploying the existing courier API as Vercel Python Functions."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from typing import Any

from .algorithms import create_plan
from .data import SAMPLE_DATA
from .server import MAX_REQUEST_BYTES, validate_request


def plan_request(body: bytes) -> tuple[int, dict[str, Any]]:
    """Validate a JSON request and return the shared planning API response."""
    if not body or len(body) > MAX_REQUEST_BYTES:
        return 400, {"error": "Request body must be between 1 byte and 1 MB."}
    try:
        payload = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return 400, {"error": "Request body must contain valid UTF-8 JSON."}
    try:
        validated = validate_request(payload)
        return 200, create_plan(validated)
    except (ValueError, KeyError) as error:
        return 400, {"error": str(error)}


def send_json_response(handler: BaseHTTPRequestHandler, status: int, data: Any) -> None:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def send_method_not_allowed(handler: BaseHTTPRequestHandler, allowed: str) -> None:
    body = json.dumps({"error": "Method not allowed."}).encode("utf-8")
    handler.send_response(405)
    handler.send_header("Allow", allowed)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class JsonFunctionHandler(BaseHTTPRequestHandler):
    """Shared JSON response handling for Vercel's file-based Python Functions."""

    def _send_json(self, status: int, data: Any) -> None:
        send_json_response(self, status, data)

    def _send_method_not_allowed(self, allowed: str) -> None:
        send_method_not_allowed(self, allowed)


class SampleFunctionHandler(JsonFunctionHandler):
    def do_GET(self) -> None:
        self._send_json(200, SAMPLE_DATA)

    def do_POST(self) -> None:
        self._send_method_not_allowed("GET")


class PlanFunctionHandler(JsonFunctionHandler):
    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_REQUEST_BYTES:
            status, result = plan_request(b"")
        else:
            status, result = plan_request(self.rfile.read(length))
        self._send_json(status, result)

    def do_GET(self) -> None:
        self._send_method_not_allowed("POST")
