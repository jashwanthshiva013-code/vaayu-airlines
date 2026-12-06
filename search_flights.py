
from mongodb_connection import connect_mongodb

db = connect_mongodb()

def search_flights(origin, destination):

    if db is None:
        print("Database connection failed!")
        return

    flights = db.flights.find({
        "origin": {"$regex": f"^{origin}$", "$options": "i"},
        "destination": {"$regex": f"^{destination}$", "$options": "i"}
    })

    results = list(flights)

    if results:
        print("\nAvailable Flights")
        print("-" * 60)

        for flight in results:
            print("Flight Number:", flight["flight_number"])
            print("Airline:", flight["airline"])
            print("From:", flight["origin"])
            print("To:", flight["destination"])
            print("Departure:", flight["departure"])
            print("Arrival:", flight["arrival"])
            print("Price: Rs.", flight["price"])
            print("Seats Available:", flight["seats_available"])
            print("-" * 60)

    else:
        print("No flights found!")

if db is not None:
    origin = input("Enter departure city: ").strip()
    destination = input("Enter destination city: ").strip()

    search_flights(origin, destination)
