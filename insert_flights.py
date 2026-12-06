
from mongodb_connection import connect_mongodb

db = connect_mongodb()

if db is not None:

    flights = [
        {
            "flight_number": "AI101",
            "airline": "Air India",
            "origin": "Hyderabad",
            "destination": "Delhi",
            "departure": "08:00 AM",
            "arrival": "10:30 AM",
            "price": 4500,
            "seats_available": 45
        },
        {
            "flight_number": "6E202",
            "airline": "IndiGo",
            "origin": "Hyderabad",
            "destination": "Mumbai",
            "departure": "11:00 AM",
            "arrival": "12:45 PM",
            "price": 3500,
            "seats_available": 30
        },
        {
            "flight_number": "AI303",
            "airline": "Air India",
            "origin": "Delhi",
            "destination": "Bangalore",
            "departure": "02:00 PM",
            "arrival": "04:45 PM",
            "price": 5200,
            "seats_available": 25
        },
        {
            "flight_number": "6E404",
            "airline": "IndiGo",
            "origin": "Mumbai",
            "destination": "Hyderabad",
            "departure": "06:00 PM",
            "arrival": "07:30 PM",
            "price": 3200,
            "seats_available": 40
        }
    ]

    for flight in flights:
        db.flights.update_one(
            {"flight_number": flight["flight_number"]},
            {"$set": flight},
            upsert=True
        )

    print("Flight details inserted successfully!")
    print("Total flights:", db.flights.count_documents({}))
