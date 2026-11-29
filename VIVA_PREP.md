# Mini Courier Planner — Viva Preparation

## 60-second project introduction

Mini Courier Planner is a local Python application with a browser-based dashboard. It takes parcel deadlines, priorities, values, weights, a vehicle capacity and a road graph. Merge sort orders the parcel queue; 0/1 knapsack dynamic programming chooses a high-value load; Dijkstra computes the shortest paths between the depot and delivery points; and nearest neighbor builds a round trip that 2-opt tries to improve. The dashboard displays parcel decisions, route legs and seven-run median benchmarks. The sample selects 6 of 9 parcels, loads 17.5 kg out of 18 kg, and finds a 28 km tour after reducing the initial 31 km tour by 3 km.

## Common questions and answers

### 1. What problem does the project solve?

It simulates courier dispatch planning: select parcels that fit a vehicle, prioritize delivery deadlines, find shortest road paths, and suggest a closed delivery route back to the depot.

### 2. Where is each algorithm implemented?

- `courier_planner/algorithms.py`: merge sort, 0/1 knapsack, Dijkstra, nearest-neighbor route, 2-opt and runtime benchmarks.
- `courier_planner/data.py`: example parcels and road network.
- `courier_planner/server.py`: local HTTP API and input validation.
- `web/index.html`: interactive dashboard.
- `tests/test_algorithms.py`: algorithm and validation tests.

### 3. Why use merge sort?

Merge sort is a clear divide-and-conquer comparison sort with O(n log n) time. This project implements it explicitly to demonstrate the algorithm, then compares it against Python's built-in Timsort using the same sort key.

### 4. How are parcels sorted?

First by the earliest deadline, then by the highest priority, and finally by parcel ID for deterministic ordering.

### 5. Why use 0/1 knapsack?

Every parcel is either loaded once or not loaded. The weight limit is the knapsack capacity, and parcel value is the objective being maximized.

### 6. What is the knapsack objective?

The planner maximizes total value first. Only when value is tied does it prefer earlier deadlines, higher aggregate priority, and then the lighter load. Deadline urgency never replaces a higher-value feasible solution.

### 7. Why convert kilograms into tenths?

The app accepts weights in 0.1 kg increments. Converting weight and capacity to integer tenths avoids floating-point rounding in the DP table.

### 8. What is the knapsack complexity?

For n parcels and capacity C measured in tenths of a kilogram, the implemented dynamic program uses O(nC) time and O(nC) storage.

### 9. How is the road network represented?

Locations are vertices. Each road becomes two weighted graph edges because the sample roads are bidirectional. The edge weight represents illustrative kilometres.

### 10. Why is Dijkstra appropriate?

Road weights are positive, and Dijkstra finds a shortest path from a source to other locations in a weighted graph. The implementation uses a binary heap; typical complexity is O((V + E) log V).

### 11. What does nearest neighbor do?

Starting from the depot, it repeatedly visits the closest unvisited delivery destination, then adds a return to the depot. It quickly constructs a practical initial tour but is not guaranteed to be optimal.

### 12. How does 2-opt improve the route?

It tests pairs of tour edges. When reconnecting those two edges the other way produces a shorter route, it reverses the stops between them. The search repeats until no tested swap reduces the distance.

### 13. Is this route guaranteed to be the shortest possible tour?

No. Dijkstra returns shortest road paths between individual stops. Nearest neighbor and 2-opt approximate the multi-stop travelling-salesperson problem and do not guarantee its global optimum.

### 14. Does the system guarantee every delivery meets its deadline?

No. Deadlines affect sorting and equal-value packing tie-breaks. The project does not estimate travel time, traffic or arrival times, so it cannot guarantee deadline feasibility.

### 15. What does the sample result show?

The sample has 9 parcels and an 18 kg limit. It selects 6 parcels weighing 17.5 kg and worth 490 points. The resulting 28 km closed route is 3 km shorter than the initial 31 km nearest-neighbor tour.

### 16. How are runtimes measured?

Each algorithm is warmed up once, timed seven times with Python's high-resolution performance counter, and reported as the median. Synthetic input sizes are 30, 100 and 300. Measurements vary by computer.

### 17. What does the API provide?

- `GET /`: the web dashboard.
- `GET /api/sample`: sample trip data.
- `POST /api/plan`: validated JSON input and the resulting plan, timings and benchmarks.

### 18. How do you run and test the project?

Start the app with `python app.py`, open `http://127.0.0.1:8000`, and run automated tests with `python -m unittest discover -s tests -v`. The app uses Python's standard library and needs no package installation.

### 19. What are important limitations?

The dataset is illustrative; there is no live map, traffic, travel-time or deadline-feasibility model. The project supports one vehicle, uses heuristic routing, does not persist browser edits to a database, and benchmarks only small synthetic inputs.

### 20. What would you improve next?

Add estimated arrival times and late-delivery warnings, CSV import/export, multiple vehicles, persistent storage, and route comparisons across several starting orders.

## Short demo checklist

1. Run `python app.py` in the VS Code terminal.
2. Open `http://127.0.0.1:8000`.
3. Point out the 18 kg capacity and editable sample parcel list.
4. Choose **Run route planner**.
5. Explain the selected/deferred parcels and the value-first knapsack tie-break.
6. Follow the route legs and explain Dijkstra versus the multi-stop heuristic.
7. Highlight 31 km initial route → 28 km after 2-opt.
8. Show the runtime chart and clarify that times are seven-run local medians.
9. Mention the 12 automated tests and the documented limitations.

## Important honest explanations

- The roads and parcel details are sample data; they are not sourced from live mapping services.
- A lower 2-opt tour distance is an improvement over the initial tour, not proof of the global optimum.
- Deadline urgency is only a tie-break after parcel value; there is no delivery-time feasibility model.
- Runtime values depend on computer hardware, interpreter and system load.
