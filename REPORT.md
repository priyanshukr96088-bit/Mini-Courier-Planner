# Design & Analysis of Algorithms (ETCCDA302)
## Capstone Assignment

### Mini Courier Planner
#### Integrated Parcel Prioritization, Knapsack Packing and Route Optimization

**K.R. Mangalam University, Gurugram, Haryana**  
**Programme:** B.Tech Computer Science & Engineering (B.Tech CSE )  
**Faculty In-Charge:** Dr. Shweta Agarwal  
**Assessment Type:** Coding-based Capstone (100 Marks scaled down to 10 marks)  
**Mapped Course Outcomes:** CO1, CO2, CO3, CO4  
**Bloom's Level:** L5 (Create / Evaluate)  
**Submission Mode:** Zosima Platform / File Upload / GitHub Repository Link

**Project repository:** `Mini_Courier-Planner`  
**Implementation:** Python 3.13, standard-library HTTP server, HTML/CSS/JavaScript  

---

## Abstract

This project develops ParcelPilot, a local courier-planning prototype that combines several Design and Analysis of Algorithms techniques in one working application. Given a set of parcels, a vehicle weight limit and a road network, the system sorts parcels by delivery deadline, uses 0/1 dynamic programming to choose a high-value load, finds shortest paths with Dijkstra's algorithm, and improves a closed delivery tour using nearest-neighbor construction followed by 2-opt local search.

The browser dashboard lets a user edit the sample parcel queue and vehicle capacity, calculate a plan, inspect the chosen and deferred parcels, visualize the road network, review every route leg, and compare algorithm runtimes. The included illustrative sample selects 6 of 9 parcels, loads 17.5 kg worth 490 points into an 18 kg vehicle, and produces a 28 km return route. In this example, 2-opt reduces the initial 31 km nearest-neighbor tour by 3 km.

The application uses only Python's standard library at runtime. Twelve automated tests cover sorting, optimal packing and tie-breaking, shortest-path reconstruction, route improvement, disconnected destinations, input validation and benchmark metadata. The road distances and parcels are demonstrative test data, not live maps or operational delivery records.

**Keywords:** merge sort, dynamic programming, 0/1 knapsack, graph, Dijkstra, travelling salesperson problem, nearest neighbor, 2-opt, benchmarking.

## 1. Introduction

Courier dispatch involves linked decisions: which parcels fit in the vehicle, which deliveries should be considered first, how to travel between delivery points, and how an algorithm behaves as the input grows. This capstone brings those questions together in a browser-based simulation backed by a Python application.

The main design goal is to make the decisions observable. The dashboard shows parcel attributes and selection decisions, displays the recommended closed route and its road paths, and reports measured runtimes. The algorithms are implemented in a small Python package so they can be independently tested without the browser.

### 1.1 Problem statement

Given:

- a list of parcels with destination, weight, value, delivery deadline and priority;
- a maximum vehicle capacity;
- one starting depot; and
- an undirected, weighted road graph;

produce a prioritized parcel list, select parcels within the weight capacity, find shortest road paths, construct a delivery tour that returns to the depot, and report component runtimes.

### 1.2 Project objectives

1. Apply comparison sorting to order parcels by deadline and urgency.
2. Apply 0/1 knapsack dynamic programming to select a feasible high-value load.
3. Model locations and roads as a weighted graph and apply Dijkstra's algorithm.
4. Construct and improve a closed delivery tour with nearest neighbor and 2-opt.
5. Compare algorithm runtimes on reproducible, increasing input sizes.
6. Deliver an interactive local UI, validated HTTP API and focused automated tests.

## 2. Scope and assumptions

- Parcel weights and vehicle capacity are represented in increments of 0.1 kg.
- Parcel value is a whole-number score used by the packing objective; it is not a currency amount.
- Priorities range from 1 (flexible) to 5 (critical).
- Roads are two-way and road distances are illustrative kilometres.
- A selected parcel requires the route to visit its destination. Multiple selected parcels at one destination require only one stop.
- The tour starts at the selected depot and returns to it.
- If any required delivery location is disconnected from the other required route locations, the planner reports an error instead of returning an incomplete route.
- Delivery deadlines influence sorting and break ties between equal-value packing solutions. The application does not calculate arrival times or guarantee that deadlines can be met.
- Nearest neighbor and 2-opt are heuristics. The resulting tour is not guaranteed to be the globally optimal travelling-salesperson tour.
- Sample parcel and road data are fictional examples intended for algorithm demonstrations.

## 3. System design

### 3.1 Architecture

```text
┌──────────────────────┐       GET /api/sample
│ Browser dashboard    │ ───────────────────────────┐
│ HTML / CSS / JS      │                            ▼
│ Edit and view plan   │       POST /api/plan   ┌──────────────────────┐
└──────────────────────┘ ─────────────────────► │ Python local HTTP    │
          ▲                                      │ server and validation│
          │ JSON plan response                   └──────────┬───────────┘
          └─────────────────────────────────────────────────┤
                                                            ▼
                                     ┌─────────────────────────────────────┐
                                     │ Merge sort → knapsack DP → Dijkstra │
                                     │ → nearest neighbor → 2-opt → timing │
                                     └─────────────────────────────────────┘
```

The browser sends JSON requests to a `ThreadingHTTPServer` bound to `127.0.0.1:8000`. The server validates the submitted locations, roads, capacity and parcel fields, then invokes the planning pipeline. The result is returned as JSON and rendered as metrics, a route diagram, a parcel-decision table and benchmark bars.

The server provides `GET /`, `GET /api/sample`, and `POST /api/plan`. There is no separate database: changes made to the parcel queue are held in the browser page and sent with each plan request.

### 3.2 Source-code map

| File | Responsibility |
|---|---|
| `app.py` | Starts the local application server. |
| `courier_planner/data.py` | Supplies the sample depot, parcels, road connections and capacity. |
| `courier_planner/server.py` | Serves the browser app and JSON endpoints; validates request data. |
| `courier_planner/algorithms.py` | Implements sorting, packing, graph paths, route planning and benchmarks. |
| `web/index.html` | Provides the responsive dashboard and browser-side controls/rendering. |
| `tests/test_algorithms.py` | Exercises algorithm behaviour and API input validation. |

## 4. Algorithms and analysis

### 4.1 Parcel prioritization: stable merge sort

**Location:** `courier_planner/algorithms.py` — `merge_sort()` and `sort_parcels()`.

The key used to order each parcel is:

1. earliest deadline first;
2. highest priority first when deadlines are equal; and
3. parcel ID as a deterministic final tie-break.

For \(n\) parcels, merge sort takes \(O(n \log n)\) time. Its explicit implementation makes the divide-and-conquer comparison-sort requirement visible; the performance section compares it with Python's built-in Timsort using the same ordering key.

**Example:** For deadlines 08:00 and 09:00, the 08:00 parcel appears first. For two 09:00 parcels, priority 5 appears before priority 2.

### 4.2 Vehicle packing: 0/1 knapsack dynamic programming

**Location:** `courier_planner/algorithms.py` — `optimize_packing()`.

The vehicle-loading problem is modelled as 0/1 knapsack. Each parcel can be selected at most once. Weight is converted into integral 0.1 kg units so that the dynamic-programming capacity is an integer.

For \(n\) parcels and capacity \(C\) in 0.1 kg units, this implementation runs in \(O(nC)\) time and uses \(O(nC)\) storage for its score and reconstruction tables.

Solutions are compared lexicographically:

1. maximize total parcel value;
2. if value ties, prefer the solution with the larger sum of deadline-urgency scores (`1440 - deadline_minutes`);
3. if still tied, maximize the sum of priority values; and
4. if still tied, prefer the lighter total load.

**Important interpretation:** deadline urgency is a *tie-break* only. It never replaces a higher-value feasible solution and is not a promise that a selected parcel will arrive before its deadline.

### 4.3 Road network and shortest paths: Dijkstra

**Location:** `courier_planner/algorithms.py` — `build_graph()` and `dijkstra()`.

Locations are graph vertices. Each road is stored as a weighted edge in both directions. Dijkstra's algorithm uses a binary heap to repeatedly expand the currently nearest unvisited location and records predecessor links so each shortest path can be reconstructed.

With a binary heap, its typical time complexity is \(O((V+E)\log V)\) for \(V\) vertices and \(E\) edges. Dijkstra requires non-negative edge weights; the HTTP validator only accepts positive road distances.

### 4.4 Multi-stop route: nearest neighbor + 2-opt

**Location:** `courier_planner/algorithms.py` — `plan_route()`.

1. Run Dijkstra from each required delivery location and the depot to obtain distances between stops.
2. Starting at the depot, repeatedly visit the nearest unvisited delivery destination. This constructs an initial closed tour.
3. Evaluate pairs of tour edges. When reconnecting those edges in the opposite order reduces the route distance, reverse the intervening stop segment.
4. Repeat improvements until no tested 2-opt swap shortens the tour.
5. Expand each tour leg into its underlying shortest-road path and report total distance, initial distance and distance saved.

If \(k\) is the number of delivery stops, one full 2-opt neighbourhood scan checks \(O(k^2)\) edge pairs. The search can perform multiple improving scans; because this is a heuristic local search, it offers no guarantee of finding a globally optimal TSP solution.

### 4.5 Runtime measurements

**Location:** `courier_planner/algorithms.py` — `_median_runtime_ms()` and `benchmark_algorithms()`.

Each algorithm is warmed up once, then timed seven times with `perf_counter_ns`. The report uses the median of those seven measurements. Deterministic pseudo-random data are generated from a fixed seed; benchmark input sizes are 30, 100 and 300 items/nodes.

Sorting compares the implemented merge sort with Python's Timsort. Knapsack measures increasing parcel counts and capacity. Dijkstra runs on a generated sparse graph. These are small teaching benchmarks: their runtimes describe one local execution environment and should not be treated as universal performance guarantees.

## 5. Sample run and results

The sample data contain 8 locations, 14 two-way roads, 9 parcels and an 18 kg vehicle capacity.

### 5.1 Packing result

| Measure | Sample result |
|---|---:|
| Parcels available | 9 |
| Parcels loaded | 6 |
| Parcels deferred | 3 |
| Vehicle capacity | 18.0 kg |
| Selected load | 17.5 kg |
| Remaining capacity | 0.5 kg |
| Total selected parcel value | 490 points |

Selected parcels: P-104 Legal documents, P-101 Medical supplies, P-102 Laptop order, P-106 Camera equipment, P-107 Book bundle and P-109 Gift parcel.

Deferred parcels: P-103 Fresh produce, P-105 Home appliance and P-108 Urgent spare part. The selection maximizes total value under the sample capacity; deadlines and priority break ties between otherwise equal-value solutions.

### 5.2 Delivery route

| Leg | Delivery segment | Shortest road path | Distance |
|---:|---|---|---:|
| 1 | Depot → Old Town | Depot → Old Town | 4 km |
| 2 | Old Town → Hillview | Old Town → Riverside → Hillview | 9 km |
| 3 | Hillview → Tech Park | Hillview → Tech Park | 5 km |
| 4 | Tech Park → University | Tech Park → University | 3 km |
| 5 | University → Depot | University → Depot | 7 km |
| **Total** | **Closed round trip** |  | **28 km** |

The initial nearest-neighbor tour was 31 km. The improved tour is 28 km, saving 3 km (approximately 9.7% of the initial distance).

### 5.3 Benchmark observations

The following measurements were captured from the project's seven-run median benchmark in the local Python 3.13 environment. Values are milliseconds and vary with the machine and system load.

| Input size | Merge sort | Python Timsort | Knapsack DP | Dijkstra |
|---:|---:|---:|---:|---:|
| 30 items / nodes | 0.147 | 0.019 | 1.463 | 0.066 |
| 100 items / nodes | 0.999 | 0.058 | 9.600 | 0.150 |
| 300 items / nodes | 3.383 | 0.162 | 79.954 | 1.230 |

In this run, the measured times increase as test inputs grow. Timsort is faster than the pedagogical merge-sort implementation at these small sizes; the knapsack runtime grows most noticeably as both parcel count and capacity increase. Benchmark graphs and capacities differ by size, so this table is an educational runtime comparison, not a controlled proof of asymptotic complexity.

## 6. User interface and how to operate it

The dashboard offers:

- a depot selector and vehicle-capacity input;
- an editable sample parcel queue with add and remove controls;
- an SVG road-network view with the chosen route highlighted;
- summary metrics for selected parcels, payload, value and route distance;
- route-leg and selected/deferred parcel tables; and
- a runtime chart and short algorithm explanations.

### Run the application

1. Open the project folder in VS Code and choose **Terminal → New Terminal**.
2. Run `python app.py`.
3. Open `http://127.0.0.1:8000` in a browser.
4. Change the capacity or parcel queue, then choose **Run route planner**.
5. Press **Ctrl+C** in the terminal to stop the server.

No third-party packages are needed to run the application.

### Run the automated tests

```powershell
python -m unittest discover -s tests -v
```

## 7. Testing and verification

The test suite contains 12 tests in four groups:

- **Sorting:** deadline, priority and deterministic ID order.
- **Knapsack:** value-optimal selection, priority and deadline tie-breaks, and protection against deadlines overriding higher parcel value.
- **Graph and route:** Dijkstra path reconstruction, depot-return tour, measurable 2-opt improvement and disconnected-network errors.
- **Validation and benchmarking:** sample request validation, unsupported weight precision and seven-repetition benchmark metadata.

**Verification record:** all 12 unit tests passed; the Python sources compiled successfully with `python -m compileall`. The browser/API sample run returned the figures recorded in Section 5.

## 8. Limitations and future work

### Current limitations

1. The application uses manually supplied sample roads and does not connect to GPS, live maps, traffic feeds or geocoding.
2. Deadline handling affects parcel order and equal-value packing tie-breaks, but there is no travel-time estimate or deadline-feasibility check.
3. The route heuristic does not guarantee a globally optimal travelling-salesperson tour.
4. The prototype plans one vehicle and one closed trip at a time.
5. Parcel changes are kept in page state and are not persisted to a database.
6. Benchmarks use small synthetic graphs and data; their wall-clock times can vary across hardware and operating-system load.

### Possible extensions

- Estimate arrival times using configurable road speeds and flag late deliveries.
- Add CSV import/export for parcel queues and report results.
- Compare nearest neighbor with multiple starting orders or a stronger route-search heuristic.
- Support multiple vehicles with separate capacity and route plans.
- Add persistent storage and a real map-data provider if the application is extended beyond the local coursework demonstration.

## 9. Conclusion

Mini Courier Planner integrates sorting, dynamic programming, graph shortest paths, approximation heuristics and runtime analysis into one interactive Python project. Merge sort creates an auditable deadline-ordered list; knapsack DP selects a value-maximizing load; Dijkstra supplies realistic shortest road legs; and 2-opt measurably improves the initial nearest-neighbor tour. A browser dashboard, input validation and automated tests make the algorithm pipeline demonstrable and repeatable.

The prototype meets the intended educational objective of connecting the four algorithmic components in a working courier-planning simulation, while documenting that its illustrative distances, deadline tie-break and approximate route have clear real-world limitations.

## References

1. Cormen, T. H., Leiserson, C. E., Rivest, R. L. and Stein, C. *Introduction to Algorithms*, 4th ed., MIT Press, 2022.
2. Kleinberg, J. and Tardos, É. *Algorithm Design*, Pearson, 2005.
3. Python Software Foundation. *Python 3 Library Reference* — `heapq`, `time`, `statistics`, `random`, and `http.server`. https://docs.python.org/3/library/
4. Project source code, sample dataset and test suite included in the `Mini_Courier-Planner` submission.

---

**Submission checklist**

- Run the project and capture your own application screenshots if your instructor/platform requires them.
- Verify the submission link or uploaded project folder before the deadline.
