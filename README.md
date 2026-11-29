# Mini Courier Planner

A complete local courier-planning application for the algorithms capstone. It combines an interactive browser dashboard with a Python JSON API and a testable, standard-library algorithm package. There are no external packages to install and no network services to configure.

## Run from the VS Code terminal

Open this project folder in VS Code, open **Terminal → New Terminal**, then run:

```powershell
python app.py
```

Open **http://127.0.0.1:8000** in a browser. Keep the terminal open while using the app; press **Ctrl+C** to stop the server. If port 8000 is already in use, run `python -c "from courier_planner.server import serve; serve(port=8001)"` and open `http://127.0.0.1:8001`.

## Use the planner

1. Choose a starting depot and vehicle capacity.
2. Keep the sample queue, remove parcels, or add parcels with a destination, deadline, weight, value and priority.
3. Select **Run route planner** to calculate the packing plan, shortest road legs, return route and performance measurements.
4. Use **Reset sample** to restore the complete example dataset.

Parcel priority is an integer from 1 (flexible) to 5 (critical). The knapsack maximizes total value points first. For equal-value packing plans, it prefers the plan with earlier delivery deadlines, then higher aggregate priority, then the lighter load. Therefore, a deadline or priority never causes the planner to sacrifice a higher-value feasible load. Parcel weights and vehicle capacity use 0.1 kg precision.

## Algorithms and design

| Phase | Technique | Purpose |
|---|---|---|
| Parcel prioritization | Stable merge sort, O(n log n) | Sort by earliest deadline, then highest urgency, then parcel ID |
| Vehicle loading | 0/1 dynamic programming | Maximize parcel value without exceeding payload capacity; for equal-value plans, prefer earlier deadlines, higher aggregate priority, and lighter loads |
| Shortest paths | Dijkstra with a binary heap | Find the shortest road path between delivery points |
| Delivery tour | Nearest neighbor + 2-opt | Improve the initial closed tour by repeatedly replacing crossing/expensive edge pairs with shorter alternatives |
| Performance | Warm-up + seven-run median using `perf_counter_ns` | Compare merge sort, Python Timsort, knapsack DP and Dijkstra on reproducible growing inputs |

Roads are undirected and their distances are illustrative kilometres. The route first computes shortest road paths, then uses those paths as the distances for nearest-neighbor route construction and 2-opt improvement. This heuristic is practical, not guaranteed to find the globally optimal TSP tour. On equal-value packing plans, earlier `HH:MM` deadlines are preferred by summing `1440 - deadline_minutes`; deadline feasibility is not a hard constraint and does not model travel-time delays.

## API

- `GET /` — browser dashboard
- `GET /api/sample` — sample depot, locations, roads and parcels
- `POST /api/plan` — validated input JSON; returns prioritized parcels, selected/deferred parcels, route legs, total distance, measured runtimes and benchmarks

The server binds to `127.0.0.1` by default. It is intended for local coursework demonstrations, not deployment to an untrusted public network.

## Deploy to Vercel

The project includes Vercel file-based Python Functions for `/api/sample` and `/api/plan`, a root rewrite to the browser dashboard, and a `.python-version` file selecting Python 3.13. The existing `python app.py` local workflow remains unchanged.

See [VERCEL_DEPLOYMENT.md](./VERCEL_DEPLOYMENT.md) for dashboard and CLI deployment steps. No additional Python packages are needed for the Vercel handlers.

## Run tests

From the project directory:

```powershell
python -m unittest discover -s tests -v
```

Tests cover deadline/priority sorting, value-optimal knapsack selection, deadline/priority tie-breaking, shortest-path reconstruction, 2-opt tour improvement, disconnected destinations, median-benchmark metadata, sample API validation and unsupported weight precision.
Vercel function adapters and request validation are tested in `tests/test_vercel_api.py`.

## Project report and viva files

- `REPORT.html` — formatted report for a browser; use **Print / Save as PDF** to export it.
- `REPORT.md` — editable report source.
- `REPORT.pdf` — submission-ready PDF report.
- `VIVA_PREP.md` — viva questions, concise answers and a demo checklist.
- `generate_artifacts.py` — regenerate the HTML report after editing `REPORT.md`.
- `VERCEL_DEPLOYMENT.md` — deployment instructions for Vercel.

Regenerate the HTML report from the project directory with:

```powershell
python generate_artifacts.py
```

## Project layout

```text
app.py                    Local server entry point
api/                       Vercel Python API handlers
vercel.json                Static dashboard rewrite for deployment
.python-version            Python runtime version for Vercel
REPORT.html                Formatted, printable capstone report
REPORT.md                  Editable capstone report source
REPORT.pdf                 Submission-ready report PDF
VIVA_PREP.md               Viva questions and demo checklist
generate_artifacts.py      Markdown-to-HTML report generator
courier_planner/
  algorithms.py            Merge sort, knapsack, Dijkstra, route planning, benchmarks
  data.py                  Sample courier dataset
  server.py                Local HTTP server, request validation and JSON API
  vercel_api.py            Shared handlers for Vercel serverless functions
web/index.html              Responsive interactive dashboard
tests/                      Algorithm, validation and Vercel API tests
```
