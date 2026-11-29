"""Local-only HTTP server and JSON API for the Mini Courier Planner."""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .algorithms import create_plan
from .data import SAMPLE_DATA

ROOT = Path(__file__).resolve().parent.parent
INDEX_FILE = ROOT / "web" / "index.html"
MAX_REQUEST_BYTES = 1_000_000


def _number(value: Any, label: str, *, minimum: float, maximum: float) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a number.")
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{label} must be a number.") from error
    if not minimum <= number <= maximum:
        raise ValueError(f"{label} must be between {minimum:g} and {maximum:g}.")
    return number


def validate_request(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")
    locations = payload.get("locations")
    parcels = payload.get("parcels")
    roads = payload.get("roads")
    if not isinstance(locations, list) or not 1 <= len(locations) <= 120:
        raise ValueError("Provide between 1 and 120 locations.")
    if any(not isinstance(node, str) or not node.strip() or len(node) > 60 for node in locations):
        raise ValueError("Each location must be a non-empty name of at most 60 characters.")
    locations = [node.strip() for node in locations]
    if len(set(locations)) != len(locations):
        raise ValueError("Location names must be unique.")
    start = payload.get("start")
    if start not in locations:
        raise ValueError("Starting depot must be one of the listed locations.")
    if not isinstance(parcels, list) or not 1 <= len(parcels) <= 100:
        raise ValueError("Provide between 1 and 100 parcels.")
    capacity = _number(payload.get("capacity"), "Vehicle capacity", minimum=0.1, maximum=500)
    if round(capacity * 10) != capacity * 10:
        raise ValueError("Vehicle capacity must use at most one decimal place.")

    clean_parcels = []
    seen_ids: set[str] = set()
    for index, parcel in enumerate(parcels, start=1):
        if not isinstance(parcel, dict):
            raise ValueError(f"Parcel {index} must be an object.")
        parcel_id = str(parcel.get("id", "")).strip()
        name = str(parcel.get("name", "")).strip()
        destination = parcel.get("destination")
        deadline = parcel.get("deadline")
        if not parcel_id or len(parcel_id) > 40 or parcel_id in seen_ids:
            raise ValueError(f"Parcel {index} needs a unique ID of at most 40 characters.")
        if not name or len(name) > 100:
            raise ValueError(f"Parcel {parcel_id} needs a name of at most 100 characters.")
        if destination not in locations:
            raise ValueError(f"Parcel {parcel_id} has an unknown destination.")
        if not isinstance(deadline, str) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", deadline):
            raise ValueError(f"Parcel {parcel_id} deadline must use 24-hour HH:MM format.")
        weight = _number(parcel.get("weight"), f"{parcel_id} weight", minimum=0.1, maximum=500)
        if round(weight * 10) != weight * 10:
            raise ValueError(f"{parcel_id} weight must use at most one decimal place.")
        value = _number(parcel.get("value"), f"{parcel_id} value", minimum=0, maximum=1_000_000)
        if not value.is_integer():
            raise ValueError(f"{parcel_id} value must be a whole number.")
        priority = _number(parcel.get("priority"), f"{parcel_id} priority", minimum=1, maximum=5)
        if not priority.is_integer():
            raise ValueError(f"{parcel_id} priority must be a whole number from 1 to 5.")
        seen_ids.add(parcel_id)
        clean_parcels.append({
            "id": parcel_id,
            "name": name,
            "destination": destination,
            "weight": weight,
            "value": int(value),
            "deadline": deadline,
            "priority": int(priority),
        })

    if not isinstance(roads, list) or len(roads) > 1000:
        raise ValueError("Roads must be a list of at most 1,000 connections.")
    clean_roads = []
    seen_edges: set[frozenset[str]] = set()
    for index, road in enumerate(roads, start=1):
        if not isinstance(road, dict):
            raise ValueError(f"Road {index} must be an object.")
        origin, destination = road.get("from"), road.get("to")
        if origin not in locations or destination not in locations or origin == destination:
            raise ValueError(f"Road {index} must connect two different listed locations.")
        edge = frozenset((origin, destination))
        if edge in seen_edges:
            raise ValueError(f"Road {origin} - {destination} is listed more than once.")
        seen_edges.add(edge)
        distance = _number(road.get("distance"), f"Road {origin} - {destination} distance", minimum=0.1, maximum=100_000)
        clean_roads.append({"from": origin, "to": destination, "distance": distance})

    return {
        "capacity": capacity,
        "start": start,
        "locations": locations,
        "roads": clean_roads,
        "parcels": clean_parcels,
    }


class CourierRequestHandler(BaseHTTPRequestHandler):
    server_version = "MiniCourierPlanner/1.0"

    def do_GET(self) -> None:
        if self.path == "/":
            try:
                page = INDEX_FILE.read_bytes()
            except OSError as error:
                self._send_json(500, {"error": f"Unable to read the web interface: {error}"})
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)
        elif self.path == "/api/sample":
            self._send_json(200, SAMPLE_DATA)
        else:
            self._send_json(404, {"error": "Not found."})

    def do_POST(self) -> None:
        if self.path != "/api/plan":
            self._send_json(404, {"error": "Not found."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_REQUEST_BYTES:
                raise ValueError("Request body must be between 1 byte and 1 MB.")
            payload = json.loads(self.rfile.read(length))
            plan = create_plan(validate_request(payload))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json(400, {"error": "Request body must contain valid UTF-8 JSON."})
        except (ValueError, KeyError) as error:
            self._send_json(400, {"error": str(error)})
        except (BrokenPipeError, ConnectionResetError):
            return
        else:
            self._send_json(200, plan)

    def _send_json(self, status: int, data: Any) -> None:
        encoded = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format_string: str, *args: Any) -> None:
        print(f"[{self.log_date_time_string()}] {args[0]}")


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), CourierRequestHandler)
    print(f"Mini Courier Planner is running at http://{host}:{port}")
    print("Press Ctrl+C to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Mini Courier Planner...")
    finally:
        server.server_close()


if __name__ == "__main__":
    serve()
