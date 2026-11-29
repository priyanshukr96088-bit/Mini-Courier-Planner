import json
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from api.plan import handler as PlanApiHandler
from api.sample import handler as SampleApiHandler
from courier_planner.data import SAMPLE_DATA
from courier_planner.vercel_api import (
    PlanFunctionHandler,
    SampleFunctionHandler,
    plan_request,
)


class VercelFunctionTests(unittest.TestCase):
    def request_handler(self, handler_class, method, body=None):
        server = HTTPServer(("127.0.0.1", 0), handler_class)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        request = Request(
            f"http://127.0.0.1:{server.server_port}/",
            data=body,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status, json.loads(response.read())
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

    def test_function_entrypoints_use_supported_http_handlers(self):
        self.assertIs(BaseHTTPRequestHandler, SampleApiHandler.__bases__[0])
        self.assertIs(BaseHTTPRequestHandler, PlanApiHandler.__bases__[0])
        self.assertTrue(issubclass(SampleFunctionHandler, BaseHTTPRequestHandler))
        self.assertTrue(issubclass(PlanFunctionHandler, BaseHTTPRequestHandler))

    def test_file_based_sample_endpoint_returns_sample_json(self):
        status, response = self.request_handler(SampleApiHandler, "GET")
        self.assertEqual(status, 200)
        self.assertEqual(response, SAMPLE_DATA)

    def test_file_based_plan_endpoint_returns_plan_json(self):
        status, response = self.request_handler(
            PlanApiHandler, "POST", json.dumps(SAMPLE_DATA).encode("utf-8")
        )
        self.assertEqual(status, 200)
        self.assertEqual(response["route"]["total_distance"], 28)

    def test_plan_function_reuses_existing_planner(self):
        status, response = plan_request(json.dumps(SAMPLE_DATA).encode("utf-8"))
        self.assertEqual(status, 200)
        self.assertEqual(response["route"]["method"], "Nearest neighbor + 2-opt over Dijkstra shortest paths")
        self.assertEqual(response["route"]["total_distance"], 28)
        self.assertEqual(response["packing"]["total_value"], 490)

    def test_plan_function_reports_invalid_json(self):
        status, response = plan_request(b"{not-json")
        self.assertEqual(status, 400)
        self.assertIn("valid UTF-8 JSON", response["error"])

    def test_plan_function_reports_invalid_request_fields(self):
        status, response = plan_request(b"{}")
        self.assertEqual(status, 400)
        self.assertIn("locations", response["error"])

    def test_plan_function_rejects_empty_or_oversized_body(self):
        self.assertEqual(plan_request(b"")[0], 400)
        self.assertEqual(plan_request(b"x" * 1_000_001)[0], 400)


if __name__ == "__main__":
    unittest.main()
