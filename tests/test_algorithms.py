import unittest

from courier_planner.algorithms import (
    benchmark_algorithms,
    build_graph,
    dijkstra,
    optimize_packing,
    plan_route,
    sort_parcels,
)
from courier_planner.data import SAMPLE_DATA
from courier_planner.server import validate_request


class SortingTests(unittest.TestCase):
    def test_deadline_then_priority_then_id(self):
        parcels = [
            {"id": "C", "deadline": "09:00", "priority": 2},
            {"id": "B", "deadline": "09:00", "priority": 5},
            {"id": "A", "deadline": "08:00", "priority": 1},
        ]
        self.assertEqual([item["id"] for item in sort_parcels(parcels)], ["A", "B", "C"])


class KnapsackTests(unittest.TestCase):
    def test_selects_best_value_within_capacity(self):
        parcels = [
            {"id": "heavy", "weight": 5.0, "value": 9, "priority": 5, "deadline": "12:00"},
            {"id": "left", "weight": 3.0, "value": 6, "priority": 1, "deadline": "12:00"},
            {"id": "right", "weight": 2.0, "value": 5, "priority": 1, "deadline": "12:00"},
        ]
        result = optimize_packing(parcels, 5)
        self.assertEqual({item["id"] for item in result["selected"]}, {"left", "right"})
        self.assertEqual(result["total_value"], 11)
        self.assertEqual(result["total_weight"], 5.0)

    def test_priority_breaks_equal_value_ties(self):
        parcels = [
            {"id": "low", "weight": 1.0, "value": 20, "priority": 1, "deadline": "08:00"},
            {"id": "urgent", "weight": 1.0, "value": 20, "priority": 5, "deadline": "08:00"},
        ]
        result = optimize_packing(parcels, 1)
        self.assertEqual([item["id"] for item in result["selected"]], ["urgent"])

    def test_deadline_breaks_equal_value_and_priority_ties(self):
        parcels = [
            {"id": "later", "weight": 1.0, "value": 20, "priority": 3, "deadline": "12:00"},
            {"id": "earlier", "weight": 1.0, "value": 20, "priority": 3, "deadline": "08:00"},
        ]
        result = optimize_packing(parcels, 1)
        self.assertEqual([item["id"] for item in result["selected"]], ["earlier"])
        self.assertIn("earlier deadlines", result["objective"])

    def test_deadline_does_not_override_higher_parcel_value(self):
        parcels = [
            {"id": "early", "weight": 1.0, "value": 99, "priority": 5, "deadline": "08:00"},
            {"id": "valuable", "weight": 1.0, "value": 100, "priority": 1, "deadline": "12:00"},
        ]
        result = optimize_packing(parcels, 1)
        self.assertEqual([item["id"] for item in result["selected"]], ["valuable"])
        self.assertEqual(result["total_value"], 100)


class GraphTests(unittest.TestCase):
    def test_dijkstra_uses_shorter_indirect_path(self):
        graph = build_graph(
            ["A", "B", "C"],
            [{"from": "A", "to": "B", "distance": 8},
             {"from": "A", "to": "C", "distance": 2},
             {"from": "C", "to": "B", "distance": 3}],
        )
        self.assertEqual(dijkstra(graph, "A")["B"], {"distance": 5.0, "path": ["A", "C", "B"]})

    def test_route_returns_to_depot_and_is_repeatable(self):
        graph = build_graph(
            ["Depot", "A", "B"],
            [{"from": "Depot", "to": "A", "distance": 3},
             {"from": "A", "to": "B", "distance": 2},
             {"from": "B", "to": "Depot", "distance": 4}],
        )
        result = plan_route(graph, "Depot", ["B", "A", "A"])
        self.assertEqual(result["visit_order"], ["Depot", "A", "B", "Depot"])
        self.assertEqual(result["total_distance"], 9)

    def test_two_opt_improves_nearest_neighbor_tour(self):
        coordinates = {
            "Depot": (0, 0), "A": (31, 76), "B": (70, 17),
            "C": (48, 78), "D": (61, 81), "E": (75, 9),
        }
        locations = list(coordinates)
        roads = [
            {
                "from": origin,
                "to": destination,
                "distance": round(
                    (
                        (coordinates[origin][0] - coordinates[destination][0]) ** 2
                        + (coordinates[origin][1] - coordinates[destination][1]) ** 2
                    ) ** 0.5,
                    2,
                ),
            }
            for index, origin in enumerate(locations)
            for destination in locations[index + 1:]
        ]
        result = plan_route(build_graph(locations, roads), "Depot", locations[1:])
        self.assertLess(result["total_distance"], result["initial_distance"])
        self.assertAlmostEqual(result["distance_saved"], 5.21)
        self.assertEqual(result["visit_order"][0], "Depot")
        self.assertEqual(result["visit_order"][-1], "Depot")

    def test_route_reports_unreachable_delivery(self):
        graph = build_graph(["Depot", "A"], [])
        with self.assertRaisesRegex(ValueError, "No road connection"):
            plan_route(graph, "Depot", ["A"])


class RequestValidationTests(unittest.TestCase):
    def test_sample_data_passes_api_validation(self):
        validated = validate_request(SAMPLE_DATA)
        self.assertEqual(len(validated["parcels"]), len(SAMPLE_DATA["parcels"]))

    def test_rejects_fractional_weight_below_dp_precision(self):
        payload = {**SAMPLE_DATA, "parcels": [dict(parcel) for parcel in SAMPLE_DATA["parcels"]]}
        payload["parcels"][0]["weight"] = 1.25
        with self.assertRaisesRegex(ValueError, "at most one decimal place"):
            validate_request(payload)


class BenchmarkTests(unittest.TestCase):
    def test_benchmarks_report_repeatable_median_sample_counts(self):
        results = benchmark_algorithms()
        self.assertEqual([row["size"] for row in results], [30, 100, 300])
        self.assertTrue(all(row["repeats"] == 7 for row in results))
        self.assertTrue(all(row["merge_sort_ms"] >= 0 for row in results))


if __name__ == "__main__":
    unittest.main()
