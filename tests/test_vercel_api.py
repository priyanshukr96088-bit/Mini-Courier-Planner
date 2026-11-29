import json
import unittest
from http.server import BaseHTTPRequestHandler

from courier_planner.data import SAMPLE_DATA
from courier_planner.vercel_api import (
    PlanFunctionHandler,
    SampleFunctionHandler,
    plan_request,
)


class VercelFunctionTests(unittest.TestCase):
    def test_function_entrypoints_use_supported_http_handlers(self):
        self.assertTrue(issubclass(SampleFunctionHandler, BaseHTTPRequestHandler))
        self.assertTrue(issubclass(PlanFunctionHandler, BaseHTTPRequestHandler))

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
