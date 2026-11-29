"""Core courier-planning algorithms with no third-party dependencies."""

from __future__ import annotations

import heapq
import random
import statistics
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any


Parcel = dict[str, Any]


def deadline_minutes(deadline: str) -> int:
    """Convert a validated HH:MM deadline to minutes after midnight."""
    hour, minute = (int(part) for part in deadline.split(":"))
    return hour * 60 + minute


def merge_sort(items: Sequence[Any], key: Callable[[Any], Any]) -> list[Any]:
    """Stable merge sort used for parcel priority ordering and comparison."""
    source = list(items)
    if len(source) < 2:
        return source
    middle = len(source) // 2
    left = merge_sort(source[:middle], key)
    right = merge_sort(source[middle:], key)
    merged: list[Any] = []
    left_index = right_index = 0
    while left_index < len(left) and right_index < len(right):
        if key(left[left_index]) <= key(right[right_index]):
            merged.append(left[left_index])
            left_index += 1
        else:
            merged.append(right[right_index])
            right_index += 1
    merged.extend(left[left_index:])
    merged.extend(right[right_index:])
    return merged


def sort_parcels(parcels: Sequence[Parcel]) -> list[Parcel]:
    """Order by earliest deadline, then highest priority, then parcel ID."""
    return merge_sort(
        parcels,
        key=lambda parcel: (
            deadline_minutes(str(parcel["deadline"])),
            -int(parcel["priority"]),
            str(parcel["id"]),
        ),
    )


def optimize_packing(
    parcels: Sequence[Parcel], capacity_kg: float
) -> dict[str, Any]:
    """Solve 0/1 knapsack; equal-value choices favor urgency, then lighter loads."""
    capacity_units = round(capacity_kg * 10)
    ordered = list(parcels)
    count = len(ordered)
    scores = [[(0, 0, 0, 0)] * (capacity_units + 1) for _ in range(count + 1)]
    chosen = [[False] * (capacity_units + 1) for _ in range(count + 1)]
    weights = [round(float(parcel["weight"]) * 10) for parcel in ordered]

    for row, parcel in enumerate(ordered, start=1):
        weight_units = weights[row - 1]
        parcel_value = int(parcel["value"])
        parcel_priority = int(parcel["priority"])
        deadline_urgency = 1440 - deadline_minutes(str(parcel["deadline"]))
        for available in range(capacity_units + 1):
            scores[row][available] = scores[row - 1][available]
            if weight_units <= available:
                previous = available - weight_units
                candidate = (
                    scores[row - 1][previous][0] + parcel_value,
                    scores[row - 1][previous][1] + deadline_urgency,
                    scores[row - 1][previous][2] + parcel_priority,
                    scores[row - 1][previous][3] - weight_units,
                )
                if candidate > scores[row][available]:
                    scores[row][available] = candidate
                    chosen[row][available] = True

    best_capacity = max(
        range(capacity_units + 1),
        key=lambda available: scores[count][available],
    )
    selected: list[Parcel] = []
    remaining = best_capacity
    for row in range(count, 0, -1):
        if chosen[row][remaining]:
            selected.append(ordered[row - 1])
            remaining -= weights[row - 1]
    selected.reverse()
    selected_ids = {parcel["id"] for parcel in selected}
    total_weight = sum(float(parcel["weight"]) for parcel in selected)
    return {
        "selected": selected,
        "rejected": [parcel for parcel in ordered if parcel["id"] not in selected_ids],
        "total_weight": round(total_weight, 1),
        "capacity": capacity_kg,
        "remaining_capacity": round(capacity_kg - total_weight, 1),
        "total_value": sum(int(parcel["value"]) for parcel in selected),
        "total_priority": sum(int(parcel["priority"]) for parcel in selected),
        "deadline_urgency_score": sum(
            1440 - deadline_minutes(str(parcel["deadline"])) for parcel in selected
        ),
        "capacity_units": capacity_units,
        "weight_unit_kg": 0.1,
        "objective": (
            "Maximize total value; break ties by earlier deadlines, higher priority, "
            "then lighter load."
        ),
    }


def build_graph(locations: Sequence[str], roads: Sequence[Mapping[str, Any]]) -> dict[str, list[tuple[str, float]]]:
    graph = {location: [] for location in locations}
    for road in roads:
        origin, destination = str(road["from"]), str(road["to"])
        distance = float(road["distance"])
        graph[origin].append((destination, distance))
        graph[destination].append((origin, distance))
    for neighbors in graph.values():
        neighbors.sort(key=lambda neighbor: neighbor[0])
    return graph


def dijkstra(graph: Mapping[str, Sequence[tuple[str, float]]], start: str) -> dict[str, dict[str, Any]]:
    """Return shortest distances and reconstructed paths from one start node."""
    distances = {node: float("inf") for node in graph}
    previous: dict[str, str | None] = {node: None for node in graph}
    distances[start] = 0.0
    queue: list[tuple[float, str]] = [(0.0, start)]
    while queue:
        current_distance, current = heapq.heappop(queue)
        if current_distance > distances[current]:
            continue
        for neighbor, edge_distance in graph[current]:
            candidate = current_distance + edge_distance
            if candidate < distances[neighbor]:
                distances[neighbor] = candidate
                previous[neighbor] = current
                heapq.heappush(queue, (candidate, neighbor))

    result: dict[str, dict[str, Any]] = {}
    for destination, distance in distances.items():
        path: list[str] = []
        if distance != float("inf"):
            node: str | None = destination
            while node is not None:
                path.append(node)
                if node == start:
                    break
                node = previous[node]
            path.reverse()
        result[destination] = {
            "distance": None if distance == float("inf") else round(distance, 2),
            "path": path,
        }
    return result


def plan_route(
    graph: Mapping[str, Sequence[tuple[str, float]]],
    start: str,
    destinations: Iterable[str],
) -> dict[str, Any]:
    """Build a nearest-neighbor tour, then improve it with 2-opt."""
    stops = sorted(set(destinations) - {start})
    required = [start, *stops]
    paths = {node: dijkstra(graph, node) for node in required}
    for origin in required:
        for destination in required:
            if paths[origin][destination]["distance"] is None:
                raise ValueError(f"No road connection between {origin} and {destination}")

    current = start
    remaining = set(stops)
    visit_order = [start]

    while remaining:
        reachable = [
            (float(paths[current][candidate]["distance"]), candidate)
            for candidate in remaining
            if paths[current][candidate]["distance"] is not None
        ]
        if not reachable:
            unreachable = sorted(remaining)
            raise ValueError(f"No road connection from {current} to: {', '.join(unreachable)}")
        _, destination = min(reachable)
        visit_order.append(destination)
        remaining.remove(destination)
        current = destination

    initial_tour = visit_order + ([start] if stops else [])

    def tour_distance(tour: Sequence[str]) -> float:
        return sum(
            float(paths[tour[index]][tour[index + 1]]["distance"])
            for index in range(len(tour) - 1)
        )

    initial_distance = tour_distance(initial_tour)
    tour = initial_tour.copy()
    while len(tour) >= 4:
        best_delta = -1e-9
        best_pair: tuple[int, int] | None = None
        for left in range(1, len(tour) - 2):
            for right in range(left + 1, len(tour) - 1):
                old_edges = (
                    float(paths[tour[left - 1]][tour[left]]["distance"])
                    + float(paths[tour[right]][tour[right + 1]]["distance"])
                )
                new_edges = (
                    float(paths[tour[left - 1]][tour[right]]["distance"])
                    + float(paths[tour[left]][tour[right + 1]]["distance"])
                )
                delta = new_edges - old_edges
                if delta < best_delta:
                    best_delta = delta
                    best_pair = (left, right)
        if best_pair is None:
            break
        left, right = best_pair
        tour[left:right + 1] = reversed(tour[left:right + 1])

    legs: list[dict[str, Any]] = []
    for origin, destination in zip(tour, tour[1:]):
        legs.append({
            "from": origin,
            "to": destination,
            "distance": paths[origin][destination]["distance"],
            "path": paths[origin][destination]["path"],
        })

    expanded_route = [start]
    for leg in legs:
        expanded_route.extend(leg["path"][1:])
    return {
        "visit_order": tour,
        "legs": legs,
        "expanded_route": expanded_route,
        "total_distance": round(sum(leg["distance"] for leg in legs), 2),
        "initial_distance": round(initial_distance, 2),
        "distance_saved": round(initial_distance - sum(leg["distance"] for leg in legs), 2),
        "destinations_visited": len(stops),
        "method": "Nearest neighbor + 2-opt over Dijkstra shortest paths",
    }


def _median_runtime_ms(operation: Callable[[], Any], repeats: int = 7) -> float:
    operation()
    samples = []
    for _ in range(repeats):
        started = time.perf_counter_ns()
        operation()
        samples.append((time.perf_counter_ns() - started) / 1_000_000)
    return round(statistics.median(samples), 4)


def benchmark_algorithms(seed: int = 17) -> list[dict[str, Any]]:
    """Compare algorithm runtimes using seven-run medians on growing inputs."""
    repeats = 7
    rng = random.Random(seed)
    results: list[dict[str, Any]] = []
    for size in (30, 100, 300):
        parcels = [
            {"id": f"B-{index:04}", "deadline": f"{rng.randrange(24):02}:{rng.randrange(60):02}",
             "priority": rng.randrange(1, 6), "weight": rng.randrange(1, 20) / 10,
             "value": rng.randrange(10, 250)}
            for index in range(size)
        ]
        key = lambda parcel: (deadline_minutes(parcel["deadline"]), -parcel["priority"], parcel["id"])
        merge_ms = _median_runtime_ms(lambda: merge_sort(parcels, key), repeats)
        timsort_ms = _median_runtime_ms(lambda: sorted(parcels, key=key), repeats)

        packing_items = parcels[:size]
        knapsack_ms = _median_runtime_ms(
            lambda: optimize_packing(packing_items, max(10, size / 3)), repeats
        )

        locations = [f"N{index:03}" for index in range(size)]
        roads = [
            {"from": locations[index], "to": locations[(index + 1) % size], "distance": rng.randrange(1, 20)}
            for index in range(size)
        ]
        roads.extend(
            {"from": locations[index], "to": locations[(index + size // 2) % size], "distance": rng.randrange(2, 30)}
            for index in range(0, size, 3)
        )
        graph = build_graph(locations, roads)
        dijkstra_ms = _median_runtime_ms(lambda: dijkstra(graph, locations[0]), repeats)
        results.append({
            "size": size,
            "repeats": repeats,
            "merge_sort_ms": round(merge_ms, 4),
            "timsort_ms": round(timsort_ms, 4),
            "knapsack_ms": round(knapsack_ms, 4),
            "dijkstra_ms": round(dijkstra_ms, 4),
        })
    return results


def create_plan(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Run each planning stage and report measured execution time."""
    all_parcels = payload["parcels"]
    timings: dict[str, float] = {}

    started = time.perf_counter_ns()
    prioritized = sort_parcels(all_parcels)
    timings["sorting_ms"] = (time.perf_counter_ns() - started) / 1_000_000

    started = time.perf_counter_ns()
    packing = optimize_packing(prioritized, float(payload["capacity"]))
    timings["knapsack_ms"] = (time.perf_counter_ns() - started) / 1_000_000

    graph = build_graph(payload["locations"], payload["roads"])
    destinations = {parcel["destination"] for parcel in packing["selected"]}
    started = time.perf_counter_ns()
    route = plan_route(graph, payload["start"], destinations)
    timings["route_planning_ms"] = (time.perf_counter_ns() - started) / 1_000_000

    return {
        "prioritized": prioritized,
        "packing": packing,
        "route": route,
        "timings_ms": {name: round(milliseconds, 4) for name, milliseconds in timings.items()},
        "benchmarks": benchmark_algorithms(),
        "algorithm_notes": {
            "sorting": "Stable merge sort: earliest deadline first, then higher urgency.",
            "packing": (
                "0/1 dynamic programming in 0.1 kg units. Maximize value, then earlier "
                "deadlines, higher priority, and lighter load."
            ),
            "routing": (
                "Dijkstra finds shortest road paths; nearest neighbor builds a closed tour "
                "that 2-opt then improves."
            ),
            "benchmarking": "Median runtime of seven measured repetitions after a warm-up run.",
        },
    }
