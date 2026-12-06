
from mongodb_connection import connect_mongodb

db = connect_mongodb()

def view_booking():

    if db is None:
        print("Database connection failed!")
        return

    print("\n===== VIEW BOOKING DETAILS =====")
    print("1. Search using Booking ID")
    print("2. Search using Email")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        booking_id = input("Enter Booking ID: ").strip().upper()
        query = {"booking_id": booking_id}

    elif choice == "2":
        email = input("Enter Email: ").strip()
        query = {"email": email}

    else:
        print("Invalid choice!")
        return

    bookings = list(db.bookings.find(query))

    if not bookings:
        print("No booking details found!")
        return

    for booking in bookings:
        print("\n===== BOOKING DETAILS =====")
        print("Booking ID:", booking["booking_id"])
        print("Passenger:", booking["passenger_name"])
        print("Email:", booking["email"])
        print("Flight Number:", booking["flight_number"])
        print("From:", booking["origin"])
        print("To:", booking["destination"])
        print("Seats:", booking["seats"])
        print("Total Price: Rs.", booking["total_price"])
        print("Booking Date:", booking["booking_date"])
        print("=" * 35)


if db is not None:
    view_booking()
