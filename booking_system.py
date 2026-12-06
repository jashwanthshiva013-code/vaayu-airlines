
from mongodb_connection import connect_mongodb
from datetime import datetime
from uuid import uuid4

db = connect_mongodb()

def book_flight():

    if db is None:
        print("Database connection failed!")
        return

    print("\n===== AIRLINE BOOKING SYSTEM =====")

    name = input("Enter passenger name: ").strip()
    email = input("Enter email: ").strip()
    flight_number = input("Enter flight number: ").strip().upper()

    if not name or not email or not flight_number:
        print("All fields are required!")
        return

    flight = db.flights.find_one({
        "flight_number": flight_number
    })

    if flight is None:
        print("Flight not found!")
        return

    try:
        seats = int(input("Enter number of seats: "))

        if seats <= 0:
            print("Enter a valid number of seats!")
            return

    except ValueError:
        print("Please enter a valid number!")
        return

    booking_id = "BK" + uuid4().hex[:8].upper()

    total_price = flight["price"] * seats

    booking = {
        "booking_id": booking_id,
        "passenger_name": name,
        "email": email,
        "flight_number": flight_number,
        "origin": flight["origin"],
        "destination": flight["destination"],
        "seats": seats,
        "total_price": total_price,
        "booking_date": datetime.now()
    }

    result = db.bookings.insert_one(booking)

    print("\n===== BOOKING SUCCESSFUL =====")
    print("Booking ID:", booking_id)
    print("Passenger:", name)
    print("Flight:", flight_number)
    print("Route:", flight["origin"], "to", flight["destination"])
    print("Seats:", seats)
    print("Total Price: Rs.", total_price)
    print("Booking stored successfully!")

if db is not None:
    book_flight()
