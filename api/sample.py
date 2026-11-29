"""Vercel serverless endpoint: GET /api/sample."""

from http.server import BaseHTTPRequestHandler

from courier_planner.data import SAMPLE_DATA
from courier_planner.vercel_api import send_json_response, send_method_not_allowed


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        send_json_response(self, 200, SAMPLE_DATA)

    def do_POST(self) -> None:
        send_method_not_allowed(self, "GET")
