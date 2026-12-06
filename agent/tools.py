import sqlite3
import requests
from flight_api.flight_service import search_flights
from payment.payment_service import make_test_payment

DATABASE = "airline.db"

# --------------------------------
# CREATE BOOKING
# --------------------------------

def create_booking(name, email, phone, flight_id):

    """
    Create a new airline booking.
    """

    import random
    import string

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    # Check flight
    cursor.execute(
        """
        SELECT *
        FROM flights
        WHERE flight_id = ?
        """,
        (flight_id,)
    )

    flight = cursor.fetchone()

    if flight is None:
        connection.close()
        return None

    # Find customer
    cursor.execute(
        """
        SELECT *
        FROM customers
        WHERE email = ?
        """,
        (email,)
    )

    customer = cursor.fetchone()

    # Create customer if not found
    if customer is None:

        cursor.execute(
            """
            INSERT INTO customers
            (name, email, phone)
            VALUES (?, ?, ?)
            """,
            (name, email, phone)
        )

        customer_id = cursor.lastrowid

    else:

        customer_id = customer["customer_id"]

    # Generate unique PNR
    while True:

        pnr = "".join(
            random.choices(
                string.ascii_uppercase + string.digits,
                k=6
            )
        )

        cursor.execute(
            """
            SELECT *
            FROM bookings
            WHERE pnr = ?
            """,
            (pnr,)
        )

        existing_booking = cursor.fetchone()

        if existing_booking is None:
            break

    # Create booking
    cursor.execute(
        """
        INSERT INTO bookings
        (
            customer_id,
            flight_id,
            booking_status,
            pnr
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            customer_id,
            flight_id,
            "Confirmed",
            pnr
        )
    )

    booking_id = cursor.lastrowid

    connection.commit()
    connection.close()

    # Booking information
    booking = {
        "booking_id": booking_id,
        "pnr": pnr,
        "name": name,
        "email": email,
        "phone": phone,
        "flight_id": flight_id,
        "flight_number": flight["flight_number"],
        "origin": flight["origin"],
        "destination": flight["destination"],
        "departure_time": flight["departure_time"],
        "arrival_time": flight["arrival_time"],
        "booking_status": "Confirmed"
    }

    # Send confirmation email through n8n
    try:

        response = requests.post(
            "https://airport11.app.n8n.cloud/webhook/booking-email",
            json={
                "email": booking["email"],
                "passenger_name": booking["name"],
                "pnr": booking["pnr"],
                "flight_number": booking["flight_number"],
                "origin": booking["origin"],
                "destination": booking["destination"],
                "booking_status": booking["booking_status"]
            },
            timeout=10
        )

        print(
            "Booking email notification sent:",
            response.status_code
        )

    except Exception as e:

        print(
            "Booking email notification failed:",
            e
        )

    return booking
# --------------------------------
# CANCEL BOOKING
# --------------------------------

def cancel_booking(pnr):

    """
    Cancel a booking using its PNR.
    """

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    # Check whether booking exists
    cursor.execute(
        """
        SELECT *
        FROM bookings
        WHERE pnr = ?
        """,
        (pnr,)
    )

    booking = cursor.fetchone()

    if booking is None:

        connection.close()

        return None

    # Check whether already cancelled
    if booking["booking_status"] == "Cancelled":

        connection.close()

        return {
            "pnr": pnr,
            "status": "Already Cancelled"
        }

    # Update booking status
    cursor.execute(
        """
        UPDATE bookings
        SET booking_status = ?
        WHERE pnr = ?
        """,
        ("Cancelled", pnr)
    )

    connection.commit()
    connection.close()


    # Send cancellation email through n8n
    try:

        connection = sqlite3.connect(DATABASE)
        connection.row_factory = sqlite3.Row

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                b.pnr,
                c.name,
                c.email,
                f.flight_number,
                f.origin,
                f.destination
            FROM bookings b
            JOIN customers c
                ON b.customer_id = c.customer_id
            JOIN flights f
                ON b.flight_id = f.flight_id
            WHERE b.pnr = ?
            """,
            (pnr,)
        )

        booking_details = cursor.fetchone()

        connection.close()

        if booking_details:

            response = requests.post(
                "https://airport11.app.n8n.cloud/webhook/booking-email",
                json={
                    "email": booking_details["email"],
                    "passenger_name": booking_details["name"],
                    "pnr": booking_details["pnr"],
                    "flight_number": booking_details["flight_number"],
                    "origin": booking_details["origin"],
                    "destination": booking_details["destination"],
                    "booking_status": "Cancelled"
                },
                timeout=10
            )

            print(
                "Cancellation email notification sent:",
                response.status_code
            )

    except Exception as e:

        print(
            "Cancellation email notification failed:",
            e
        )


    return {
        "pnr": pnr,
        "status": "Cancelled"
    }


# --------------------------------
# SEARCH FLIGHT
# --------------------------------

def search_flight(origin, destination):
    """
    Find a flight between two cities using SQLite.
    """

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM flights
        WHERE LOWER(origin) = LOWER(?)
        AND LOWER(destination) = LOWER(?)
        """,
        (origin, destination)
    )

    flight = cursor.fetchone()

    connection.close()

    if flight:
        return dict(flight)

    return None


# --------------------------------
# SEARCH EXTERNAL FLIGHTS
# --------------------------------

def search_external_flights(origin, destination):
    """
    Search flights using the Flight API service.
    """

    flights = search_flights(
        origin,
        destination
    )

    return flights


# --------------------------------
# SEARCH KNOWLEDGE
# --------------------------------

def search_knowledge(question):
    """
    Search the airline knowledge base using RAG.
    """

    from rag.rag_pipeline import ask_rag

    answer = ask_rag(question)

    return answer


# --------------------------------
# CHECK BOOKING
# --------------------------------

def check_booking(pnr):

    """
    Check booking details using PNR.
    """

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            b.booking_id,
            b.pnr,
            b.booking_status,
            c.name,
            c.email,
            c.phone,
            f.flight_number,
            f.origin,
            f.destination,
            f.departure_time,
            f.arrival_time
        FROM bookings b
        JOIN customers c
            ON b.customer_id = c.customer_id
        JOIN flights f
            ON b.flight_id = f.flight_id
        WHERE b.pnr = ?
        """,
        (pnr,)
    )

    booking = cursor.fetchone()

    connection.close()

    if booking is None:
        return None

    return dict(booking)


# --------------------------------
# CHECK REFUND
# --------------------------------

def check_refund(pnr):
    """
    Check refund amount for a booking.
    """

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            pnr,
            booking_status
        FROM bookings
        WHERE pnr = ?
        """,
        (pnr,)
    )

    booking = cursor.fetchone()

    connection.close()


    # Booking not found
    if booking is None:

        return None


    # Cancelled booking
    if booking["booking_status"] == "Cancelled":

        return {
            "pnr": pnr,
            "booking_status": "Cancelled",
            "refund_amount": 5000
        }


    # Confirmed booking
    if booking["booking_status"] == "Confirmed":

        return {
            "pnr": pnr,
            "booking_status": "Confirmed",
            "refund_amount": 0
        }


    # Other status
    return {
        "pnr": pnr,
        "booking_status": booking["booking_status"],
        "refund_amount": 0
    }


    


# --------------------------------
# GET OR CREATE FLIGHT
# --------------------------------

def get_or_create_flight(flight):
    """
    Find the selected flight in SQLite.
    If it does not exist, create it.
    """

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()


    # Check whether flight already exists
    cursor.execute(
        """
        SELECT *
        FROM flights
        WHERE flight_number = ?
        """,
        (flight["flight_number"],)
    )

    existing_flight = cursor.fetchone()


    if existing_flight:

        connection.close()

        return dict(existing_flight)


    # Create flight if it does not exist
    cursor.execute(
        """
        INSERT INTO flights
        (
            flight_number,
            origin,
            destination,
            departure_time,
            arrival_time
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            flight["flight_number"],
            flight["origin"],
            flight["destination"],
            flight["departure_time"],
            flight["arrival_time"]
        )
    )

    flight_id = cursor.lastrowid

    connection.commit()

    connection.close()


    return {
        "flight_id": flight_id,
        "flight_number": flight["flight_number"],
        "origin": flight["origin"],
        "destination": flight["destination"],
        "departure_time": flight["departure_time"],
        "arrival_time": flight["arrival_time"]
    }

# --------------------------------
# TEST PAYMENT TOOL
# --------------------------------

def make_payment(amount, booking_id=None):

    result = make_test_payment(amount)

    if result["status"] == "success" and booking_id is not None:

        connection = sqlite3.connect("airline.db")
        cursor = connection.cursor()

        cursor.execute("""
        INSERT INTO payments
        (payment_id, booking_id, amount, status)
        VALUES (?, ?, ?, ?)
        """, (
            result["payment_id"],
            booking_id,
            result["amount"],
            result["status"]
        ))

        connection.commit()
        connection.close()

    return result
# --------------------------------
# CREATE PENDING BOOKING
# --------------------------------

def create_pending_booking(
    name,
    email,
    phone,
    flight_id
):

    connection = sqlite3.connect("airline.db")
    cursor = connection.cursor()

    # Find existing customer
    cursor.execute(
        "SELECT customer_id FROM customers WHERE email = ?",
        (email,)
    )

    customer = cursor.fetchone()

    # Create customer if not found
    if customer is None:

        cursor.execute("""
        INSERT INTO customers
        (name, email, phone)
        VALUES (?, ?, ?)
        """, (
            name,
            email,
            phone
        ))

        customer_id = cursor.lastrowid

    else:

        customer_id = customer[0]


    # Create pending booking
    cursor.execute("""
    INSERT INTO bookings
    (customer_id, flight_id, booking_status)
    VALUES (?, ?, ?)
    """, (
        customer_id,
        flight_id,
        "Pending Payment"
    ))


    booking_id = cursor.lastrowid

    connection.commit()
    connection.close()


    return {
        "booking_id": booking_id,
        "customer_id": customer_id,
        "flight_id": flight_id,
        "booking_status": "Pending Payment"
    }
# --------------------------------
# TEST FUNCTIONS
# --------------------------------

if __name__ == "__main__":

    print("Testing refund function...")

    result = check_refund("S852LB")


    if result:

        print("\nRefund information:")

        print(
            "PNR:",
            result["pnr"]
        )

        print(
            "Booking Status:",
            result["booking_status"]
        )

        print(
            "Refund Amount:",
            result["refund_amount"]
        )

    else:

        print(
            "\nBooking not found."
        )