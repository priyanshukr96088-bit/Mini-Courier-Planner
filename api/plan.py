"""Vercel serverless endpoint: POST /api/plan."""

from http.server import BaseHTTPRequestHandler

from courier_planner.server import MAX_REQUEST_BYTES
from courier_planner.vercel_api import (
    plan_request,
    send_json_response,
    send_method_not_allowed,
)


class handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_REQUEST_BYTES:
            status, result = plan_request(b"")
        else:
            status, result = plan_request(self.rfile.read(length))
        send_json_response(self, status, result)

    def do_GET(self) -> None:
        send_method_not_allowed(self, "POST")
