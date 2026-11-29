"""Small, realistic sample network used by the web app and its demos."""

SAMPLE_DATA = {
    "capacity": 18,
    "start": "Depot",
    "locations": ["Depot", "Old Town", "Market", "University", "Riverside", "Tech Park", "Airport", "Hillview"],
    "roads": [
        {"from": "Depot", "to": "Old Town", "distance": 4},
        {"from": "Depot", "to": "Market", "distance": 3},
        {"from": "Depot", "to": "University", "distance": 7},
        {"from": "Old Town", "to": "Market", "distance": 2},
        {"from": "Old Town", "to": "Riverside", "distance": 5},
        {"from": "Market", "to": "University", "distance": 4},
        {"from": "Market", "to": "Riverside", "distance": 6},
        {"from": "University", "to": "Tech Park", "distance": 3},
        {"from": "University", "to": "Hillview", "distance": 8},
        {"from": "Riverside", "to": "Hillview", "distance": 4},
        {"from": "Riverside", "to": "Airport", "distance": 9},
        {"from": "Tech Park", "to": "Airport", "distance": 6},
        {"from": "Tech Park", "to": "Hillview", "distance": 5},
        {"from": "Hillview", "to": "Airport", "distance": 7},
    ],
    "parcels": [
        {"id": "P-101", "name": "Medical supplies", "destination": "University", "weight": 4.0, "value": 95, "deadline": "09:30", "priority": 5},
        {"id": "P-102", "name": "Laptop order", "destination": "Tech Park", "weight": 5.5, "value": 140, "deadline": "10:00", "priority": 4},
        {"id": "P-103", "name": "Fresh produce", "destination": "Market", "weight": 3.0, "value": 55, "deadline": "08:45", "priority": 3},
        {"id": "P-104", "name": "Legal documents", "destination": "Old Town", "weight": 1.0, "value": 70, "deadline": "08:30", "priority": 5},
        {"id": "P-105", "name": "Home appliance", "destination": "Riverside", "weight": 8.0, "value": 110, "deadline": "12:00", "priority": 2},
        {"id": "P-106", "name": "Camera equipment", "destination": "Hillview", "weight": 3.5, "value": 105, "deadline": "10:45", "priority": 3},
        {"id": "P-107", "name": "Book bundle", "destination": "University", "weight": 2.0, "value": 35, "deadline": "11:30", "priority": 1},
        {"id": "P-108", "name": "Urgent spare part", "destination": "Airport", "weight": 4.5, "value": 90, "deadline": "09:15", "priority": 4},
        {"id": "P-109", "name": "Gift parcel", "destination": "Old Town", "weight": 1.5, "value": 45, "deadline": "13:00", "priority": 2},
    ],
}
