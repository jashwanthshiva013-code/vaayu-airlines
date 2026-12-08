from flask import Flask, jsonify, render_template, request, session
from flask_cors import CORS
from dotenv import load_dotenv
from mongodb_connection import connect_mongodb
from agent.agent import run_agent, booking_state
from rag.rag_pipeline import ask_rag
from datetime import datetime
import uuid
import airportsdata
import os
import sqlite3
import random
import string
import re
import requests


# ============================================================
# ENVIRONMENT
# ============================================================

load_dotenv()

mongo_db = connect_mongodb()
chat_collection = mongo_db["chat_history"] if mongo_db is not None else None


# ============================================================
# FLASK APP
# ============================================================

app = Flask(__name__)
CORS(app)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "airline-ai-secret-key")


# ============================================================
# DATABASE
# ============================================================

DATABASE = "airline.db"


def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


# ============================================================
# AIRPORT DATABASE AND CITY/IATA HELPERS
# ============================================================

try:
    AIRPORT_DATABASE = airportsdata.load("IATA")

    INDIAN_AIRPORTS = {
        code: airport
        for code, airport in AIRPORT_DATABASE.items()
        if str(airport.get("country", "")).upper() == "IN"
        and airport.get("city")
    }

    INDIAN_CITIES = sorted({
        str(airport.get("city")).strip()
        for airport in INDIAN_AIRPORTS.values()
        if airport.get("city")
    })

    print("Airport database loaded:", len(AIRPORT_DATABASE), "airports")
    print("Indian airports loaded:", len(INDIAN_AIRPORTS))
    print("Indian cities loaded:", len(INDIAN_CITIES))

except Exception as error:
    print("Airport database loading failed:", error)
    AIRPORT_DATABASE = {}
    INDIAN_AIRPORTS = {}
    INDIAN_CITIES = []


CITY_IATA_OVERRIDES = {
    "hyderabad": "HYD",
    "mumbai": "BOM",
    "delhi": "DEL",
    "new delhi": "DEL",
    "bengaluru": "BLR",
    "bangalore": "BLR",
    "chennai": "MAA",
    "kolkata": "CCU",
    "pune": "PNQ",
    "ahmedabad": "AMD",
    "kochi": "COK",
    "cochin": "COK",
    "goa": "GOI",
    "jaipur": "JAI",
    "lucknow": "LKO",
    "visakhapatnam": "VTZ",
    "vizag": "VTZ",
    "thiruvananthapuram": "TRV",
    "trivandrum": "TRV",
    "varanasi": "VNS",
    "nagpur": "NAG",
    "indore": "IDR",
    "bhopal": "BHO",
    "patna": "PAT",
    "guwahati": "GAU",
    "surat": "STV",
    "coimbatore": "CJB",
    "mangalore": "IXE",
    "madurai": "IXM",
    "amritsar": "ATQ",
    "chandigarh": "IXC"
}


def clean_city_name(value):
    """Remove airline labels and punctuation from a route city value."""
    if value is None:
        return ""

    value = str(value).strip()

    value = re.split(
        r"(?:[.!?,;]\s*)?airline\s*:",
        value,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    value = re.sub(
        r"\b(?:airline|flight\s*number)\s*[:=].*$",
        "",
        value,
        flags=re.IGNORECASE
    )

    value = re.sub(r"^[\s,.;:!?]+|[\s,.;:!?]+$", "", value)
    return re.sub(r"\s+", " ", value).strip()


def city_to_iata(city):
    """Return the primary IATA code for an Indian city."""
    city = clean_city_name(city)
    if not city:
        return None

    key = city.casefold()

    if key in CITY_IATA_OVERRIDES:
        return CITY_IATA_OVERRIDES[key]

    matches = []
    for code, airport in INDIAN_AIRPORTS.items():
        airport_city = str(airport.get("city") or "").strip()
        if airport_city.casefold() == key:
            matches.append(code.upper())

    if not matches:
        return None

    # Prefer common major airport codes where multiple airports share a city.
    preferred = {
        "HYD", "BOM", "DEL", "BLR", "MAA", "CCU", "PNQ",
        "AMD", "COK", "GOI", "JAI", "LKO", "VTZ", "TRV"
    }
    for code in matches:
        if code in preferred:
            return code

    return sorted(matches)[0]


# ============================================================
# FAQ
# ============================================================

def load_faq():
    with open("data/faq.txt", "r", encoding="utf-8") as file:
        return file.read()


def search_faq(question):
    try:
        faq = load_faq()
    except (OSError, FileNotFoundError) as error:
        print("FAQ file error:", error)
        return None

    question_words = question.lower().split()
    faq_lines = faq.splitlines()

    for index, line in enumerate(faq_lines):
        if line.startswith("Q:"):
            faq_question = line[2:].strip().lower()
            if question_words and all(word in faq_question for word in question_words):
                if index + 1 < len(faq_lines):
                    return faq_lines[index + 1]

    return None


# ============================================================
# COMMON HELPERS
# ============================================================

def generate_pnr():
    characters = string.ascii_uppercase + string.digits
    return "".join(random.choices(characters, k=6))


def find_flight_by_route(origin, destination):
    connection = get_db_connection()
    try:
        return connection.execute(
            """
            SELECT *
            FROM flights
            WHERE LOWER(TRIM(origin)) = LOWER(TRIM(?))
              AND LOWER(TRIM(destination)) = LOWER(TRIM(?))
            LIMIT 1
            """,
            (origin, destination)
        ).fetchone()
    finally:
        connection.close()


def find_booking_by_pnr(pnr):
    connection = get_db_connection()
    try:
        return connection.execute(
            """
            SELECT
                bookings.booking_id,
                bookings.pnr,
                bookings.booking_date,
                customers.name,
                customers.email,
                customers.phone,
                flights.flight_number,
                flights.origin,
                flights.destination,
                bookings.booking_status
            FROM bookings
            JOIN customers
                ON bookings.customer_id = customers.customer_id
            JOIN flights
                ON bookings.flight_id = flights.flight_id
            WHERE UPPER(bookings.pnr) = UPPER(?)
            LIMIT 1
            """,
            (pnr,)
        ).fetchone()
    finally:
        connection.close()


def calculate_refund(booking):
    if booking and str(booking["booking_status"]).casefold() == "cancelled":
        return 5000
    return 0


def normalize_text_response(value):
    """Convert supported agent/RAG outputs to a safe string."""
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, dict):
        for key in ("reply", "response", "output", "answer", "message", "content"):
            candidate = value.get(key)
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip()
        return None

    if value is None:
        return None

    return str(value).strip()


def save_chat_to_mongodb(user_message, ai_response):
    global mongo_db, chat_collection

    try:
        if chat_collection is None:
            print("MongoDB unavailable. Retrying connection...")
            mongo_db = connect_mongodb()
            if mongo_db is None:
                print("MongoDB is still unavailable.")
                return
            chat_collection = mongo_db["chat_history"]

        if "session_id" not in session:
            session["session_id"] = uuid.uuid4().hex

        now = datetime.now()
        chat_collection.update_one(
            {"session_id": session["session_id"]},
            {
                "$push": {
                    "messages": {
                        "$each": [
                            {
                                "role": "user",
                                "content": str(user_message),
                                "timestamp": now
                            },
                            {
                                "role": "assistant",
                                "content": str(ai_response),
                                "timestamp": now
                            }
                        ]
                    }
                },
                "$setOnInsert": {"created_at": now},
                "$set": {"updated_at": now}
            },
            upsert=True
        )
        print("Chat saved to MongoDB successfully!")

    except Exception as error:
        print("MongoDB chat saving failed:", error)


def send_chat_log_to_n8n(user_message, ai_response):
    try:
        webhook_url = os.getenv("N8N_CHAT_WEBHOOK_URL")
        if not webhook_url:
            return

        response = requests.post(
            webhook_url,
            json={
                "user_message": str(user_message),
                "ai_response": str(ai_response)
            },
            timeout=10
        )
        print("Chat log sent to n8n:", response.status_code)

    except Exception as error:
        print("N8N chat logging failed:", error)


def send_chat_reply(message, reply, status=200):
    reply = normalize_text_response(reply) or "Sorry, I could not prepare a response."
    save_chat_to_mongodb(message, reply)
    send_chat_log_to_n8n(message, reply)
    return jsonify({"reply": reply}), status


def extract_pnr(message):
    match = re.search(
        r"\bPNR\b\s*(?:number|no\.?)?\s*[:#-]?\s*([A-Z0-9]{5,10})\b",
        message,
        re.IGNORECASE
    )
    if not match:
        return None

    value = match.group(1).upper()
    return None if value in {"STATUS", "TICKET", "NUMBER"} else value


def extract_route(message):
    """
    Extract route without swallowing trailing text such as:
    '. Airline: IndiGo' or ', airline: IndiGo'.
    """
    pattern = (
        r"\bfrom\s+(?P<origin>.+?)\s+\bto\s+"
        r"(?P<destination>.+?)"
        r"(?=(?:[.!?,;]\s*(?:airline|flight\s*number)\s*:)|[.!?]?\s*$)"
    )

    match = re.search(pattern, message, re.IGNORECASE)
    if not match:
        return None, None

    origin = clean_city_name(match.group("origin"))
    destination = clean_city_name(match.group("destination"))

    if not origin or not destination:
        return None, None

    return origin, destination


# ============================================================
# SAVE SESSION ID
# ============================================================

@app.before_request
def ensure_session_id():
    if request.endpoint == "static":
        return
    if "session_id" not in session:
        session["session_id"] = uuid.uuid4().hex


# ============================================================
# HOME
# ============================================================

@app.route("/")
def home():
    return render_template("index.html")


# ============================================================
# GET ALL FLIGHTS
# ============================================================

@app.route("/flights")
def flights():
    connection = get_db_connection()
    try:
        records = connection.execute("SELECT * FROM flights").fetchall()
        return jsonify([dict(record) for record in records])
    finally:
        connection.close()


# ============================================================
# SEARCH REAL-TIME FLIGHTS
# ============================================================

@app.route("/search-flights")
def search_flights_api():
    origin = request.args.get("origin", "").strip()
    destination = request.args.get("destination", "").strip()

    if not origin or not destination:
        return jsonify({"error": "Origin and destination are required."}), 400

    try:
        from flight_api.flight_service import search_flights
        results = search_flights(origin, destination)
        return jsonify(results)
    except Exception as error:
        app.logger.exception("Flight search error")
        return jsonify({"error": str(error)}), 500


# ============================================================
# INDIAN CITIES AUTOCOMPLETE
# ============================================================

@app.route("/api/cities", methods=["GET"])
def search_indian_cities():
    query = request.args.get("q", "").strip().casefold()

    if not query:
        return jsonify([])

    if not INDIAN_CITIES:
        return jsonify({"error": "Indian city database is not available."}), 500

    results = [
        city for city in INDIAN_CITIES
        if query in city.casefold()
    ]
    results.sort(key=lambda city: (
        not city.casefold().startswith(query),
        city.casefold()
    ))
    return jsonify(results[:20])


# ============================================================
# INDIAN AIRPORT AUTOCOMPLETE
# ============================================================

@app.route("/api/airports", methods=["GET"])
def search_airports():
    query = request.args.get("q", "").strip().casefold()

    if len(query) < 2:
        return jsonify([])

    if not AIRPORT_DATABASE:
        return jsonify({"error": "Airport database is not available."}), 500

    cities = {}
    for code, airport in INDIAN_AIRPORTS.items():
        city = str(airport.get("city") or "").strip()
        if not city or query not in city.casefold():
            continue

        city_key = city.casefold()
        if city_key not in cities:
            cities[city_key] = {
                "city": city,
                "iata": city_to_iata(city) or str(code).upper(),
                "label": city
            }

    results = list(cities.values())
    results.sort(key=lambda item: (
        not item["city"].casefold().startswith(query),
        item["city"].casefold()
    ))
    return jsonify(results[:30])


# ============================================================
# GET ALL CUSTOMERS
# ============================================================

@app.route("/customers")
def customers():
    connection = get_db_connection()
    try:
        records = connection.execute("SELECT * FROM customers").fetchall()
        return jsonify([dict(record) for record in records])
    finally:
        connection.close()


# ============================================================
# GET ALL BOOKINGS
# ============================================================

@app.route("/bookings")
def bookings():
    connection = get_db_connection()
    try:
        records = connection.execute(
            """
            SELECT
                bookings.booking_id,
                bookings.pnr,
                customers.name,
                flights.flight_number,
                flights.origin,
                flights.destination,
                bookings.booking_status
            FROM bookings
            JOIN customers
                ON bookings.customer_id = customers.customer_id
            JOIN flights
                ON bookings.flight_id = flights.flight_id
            """
        ).fetchall()
        return jsonify([dict(record) for record in records])
    finally:
        connection.close()


# ============================================================
# FLIGHT STATUS MONITORING
# ============================================================

@app.route("/api/flight-monitor", methods=["GET"])
def flight_monitor():
    connection = get_db_connection()
    try:
        records = connection.execute(
            """
            SELECT
                bookings.booking_id,
                bookings.pnr,
                customers.name AS passenger_name,
                customers.email,
                flights.flight_number,
                flights.origin,
                flights.destination,
                flight_status_monitor.previous_status,
                flight_status_monitor.current_status,
                flight_status_monitor.last_notified,
                flight_status_monitor.notification_status
            FROM flight_status_monitor
            JOIN bookings
                ON flight_status_monitor.booking_id = bookings.booking_id
            JOIN customers
                ON bookings.customer_id = customers.customer_id
            JOIN flights
                ON bookings.flight_id = flights.flight_id
            """
        ).fetchall()
        return jsonify([dict(record) for record in records])
    finally:
        connection.close()


@app.route("/api/flight-monitor/update", methods=["POST"])
def update_flight_monitor():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}

    booking_id = data.get("booking_id")
    current_status = data.get("current_status")
    notification_status = data.get("notification_status", "Not Sent")

    if not booking_id or not current_status:
        return jsonify({
            "error": "booking_id and current_status are required"
        }), 400

    connection = get_db_connection()
    try:
        connection.execute(
            """
            UPDATE flight_status_monitor
            SET
                previous_status = current_status,
                current_status = ?,
                last_notified = ?,
                notification_status = ?
            WHERE booking_id = ?
            """,
            (
                current_status,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                notification_status,
                booking_id
            )
        )
        connection.commit()
        return jsonify({
            "message": "Flight monitor updated successfully",
            "booking_id": booking_id,
            "current_status": current_status,
            "notification_status": notification_status
        })
    finally:
        connection.close()


# ============================================================
# CREATE BOOKING
# ============================================================

@app.route("/create-booking", methods=["POST"])
def create_booking():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}

    customer_id = data.get("customer_id")
    flight_id = data.get("flight_id")

    if not customer_id or not flight_id:
        return jsonify({
            "error": "customer_id and flight_id are required"
        }), 400

    connection = get_db_connection()
    try:
        customer = connection.execute(
            "SELECT * FROM customers WHERE customer_id = ?",
            (customer_id,)
        ).fetchone()

        if customer is None:
            return jsonify({"error": "Customer not found"}), 404

        flight = connection.execute(
            "SELECT * FROM flights WHERE flight_id = ?",
            (flight_id,)
        ).fetchone()

        if flight is None:
            return jsonify({"error": "Flight not found"}), 404

        pnr = generate_pnr()
        booking_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor = connection.execute(
            """
            INSERT INTO bookings
                (customer_id, flight_id, booking_status, pnr, booking_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            (customer_id, flight_id, "Confirmed", pnr, booking_date)
        )
        booking_id = cursor.lastrowid
        connection.commit()

        booking = connection.execute(
            """
            SELECT
                bookings.booking_id,
                bookings.pnr,
                customers.name,
                flights.flight_number,
                flights.origin,
                flights.destination,
                bookings.booking_status
            FROM bookings
            JOIN customers
                ON bookings.customer_id = customers.customer_id
            JOIN flights
                ON bookings.flight_id = flights.flight_id
            WHERE bookings.booking_id = ?
            """,
            (booking_id,)
        ).fetchone()

        return jsonify({
            "booking_id": booking["booking_id"],
            "pnr": booking["pnr"],
            "customer": booking["name"],
            "flight": booking["flight_number"],
            "from": booking["origin"],
            "to": booking["destination"],
            "status": booking["booking_status"]
        })
    finally:
        connection.close()


# ============================================================
# GET BOOKING BY PNR
# ============================================================

@app.route("/booking/<pnr>")
def get_booking_by_pnr(pnr):
    booking = find_booking_by_pnr(pnr.upper())

    if booking is None:
        return jsonify({"error": "Booking not found"}), 404

    return jsonify({
        "booking_id": booking["booking_id"],
        "pnr": booking["pnr"],
        "booking_date": booking["booking_date"],
        "passenger_name": booking["name"],
        "customer": booking["name"],
        "email": booking["email"],
        "phone": booking["phone"],
        "flight_number": booking["flight_number"],
        "flight": booking["flight_number"],
        "origin": booking["origin"],
        "from": booking["origin"],
        "destination": booking["destination"],
        "to": booking["destination"],
        "status": booking["booking_status"]
    })


# ============================================================
# MY TICKETS
# ============================================================

@app.route("/api/my-tickets", methods=["GET"])
def get_my_tickets():
    email = request.args.get("email", "").strip()
    phone = request.args.get("phone", "").strip()

    if not email or not phone:
        return jsonify({
            "error": "Email address and phone number are required."
        }), 400

    connection = get_db_connection()
    try:
        records = connection.execute(
            """
            SELECT
                b.booking_id,
                b.pnr,
                b.booking_date,
                b.booking_status,
                c.name AS passenger_name,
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
            WHERE LOWER(TRIM(c.email)) = LOWER(TRIM(?))
              AND TRIM(c.phone) = TRIM(?)
              AND b.pnr IS NOT NULL
              AND TRIM(b.pnr) <> ''
              AND LOWER(b.booking_status) IN ('confirmed', 'cancelled')
            ORDER BY b.booking_id DESC
            """,
            (email, phone)
        ).fetchall()

        tickets = [dict(record) for record in records]
        return jsonify({"tickets": tickets, "count": len(tickets)})

    except sqlite3.Error:
        app.logger.exception("My Tickets database query failed")
        return jsonify({
            "error": "Unable to retrieve tickets right now."
        }), 500
    finally:
        connection.close()


# ============================================================
# CANCEL BOOKING
# ============================================================

@app.route("/cancel-booking/<pnr>", methods=["POST"])
def cancel_booking(pnr):
    connection = get_db_connection()
    try:
        booking = connection.execute(
            "SELECT * FROM bookings WHERE UPPER(pnr) = UPPER(?)",
            (pnr,)
        ).fetchone()

        if booking is None:
            return jsonify({"error": "Booking not found"}), 404

        connection.execute(
            "UPDATE bookings SET booking_status = ? WHERE UPPER(pnr) = UPPER(?)",
            ("Cancelled", pnr)
        )
        connection.commit()

        return jsonify({
            "message": "Booking cancelled successfully",
            "pnr": pnr.upper(),
            "status": "Cancelled"
        })
    finally:
        connection.close()


# ============================================================
# CHAT
# ============================================================

@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            data = {}

        message = data.get("message", "")
        if not isinstance(message, str):
            message = str(message)

        message = message.strip()
        if not message:
            return jsonify({"reply": "Please enter a message."}), 400

        print("\n========== CHAT REQUEST ==========")
        print("User message:", message)

        message_lower = message.casefold()

        if "session_id" not in session:
            session["session_id"] = uuid.uuid4().hex

        # ----------------------------------------------------
        # EXTRACT FLIGHT NUMBER AND AIRLINE
        # ----------------------------------------------------

        flight_match = re.search(
            r"\b(?:flight\s*)?([A-Z]{1,3}\d{2,5}[A-Z]?)\b",
            message,
            re.IGNORECASE
        )
        requested_flight = flight_match.group(1).upper() if flight_match else None

        airline_match = re.search(
            r"\bairline\s*:\s*([^.!?,;\n]+)",
            message,
            re.IGNORECASE
        )
        airline = airline_match.group(1).strip() if airline_match else None

        # ----------------------------------------------------
        # EXTRACT ROUTE
        # ----------------------------------------------------

        origin, destination = extract_route(message)

        if origin and destination:
            print("Extracted Origin:", origin)
            print("Extracted Destination:", destination)
            print("Origin IATA:", city_to_iata(origin))
            print("Destination IATA:", city_to_iata(destination))

        print("Flight Number:", requested_flight)
        print("Airline:", airline)

        # ----------------------------------------------------
        # BOOK PREVIOUSLY SEARCHED FLIGHT
        # ----------------------------------------------------

        booking_match = re.search(
            r"\bbook\s*(?:this\s+)?(?:flight\s*)?([A-Z0-9]*\d[A-Z0-9]*)\b",
            message,
            re.IGNORECASE
        )

        if booking_match:
            requested_booking_flight = booking_match.group(1).upper()
            last_flight = session.get("last_searched_flight")

            if isinstance(last_flight, dict):
                last_flight_number = str(last_flight.get("flight_number") or "").upper()

                if last_flight_number == requested_booking_flight:
                    booking_state.clear()
                    booking_state["origin"] = last_flight.get("origin")
                    booking_state["destination"] = last_flight.get("destination")
                    booking_state["flights"] = [last_flight]
                    booking_state["selected_flight"] = last_flight
                    booking_state["step"] = "name"

                    reply = (
                        f"Great! You selected flight {requested_booking_flight} "
                        f"from {last_flight.get('origin')} to "
                        f"{last_flight.get('destination')}.\n\n"
                        "Please enter the passenger name."
                    )
                    return send_chat_reply(message, reply)

        # ----------------------------------------------------
        # PNR LOOKUP, REFUND AND STATUS
        # ----------------------------------------------------

        pnr = extract_pnr(message)
        booking = find_booking_by_pnr(pnr) if pnr else None

        if pnr and booking is None:
            return send_chat_reply(
                message,
                f"Sorry, I could not find a booking with PNR {pnr}."
            )

        if pnr and booking:
            if any(word in message_lower for word in (
                "refund", "money back", "reimbursement",
                "get my money", "return my money"
            )):
                refund_amount = calculate_refund(booking)
                reply = (
                    f"Booking {booking['pnr']} is "
                    f"{booking['booking_status']}. "
                    f"Your refund amount is ₹{refund_amount}."
                )
                return send_chat_reply(message, reply)

            if any(word in message_lower for word in ("check", "status", "details")):
                reply = (
                    f"Booking {booking['pnr']} is "
                    f"{booking['booking_status']}. "
                    f"Passenger: {booking['name']}. "
                    f"Flight: {booking['flight_number']} "
                    f"from {booking['origin']} to {booking['destination']}."
                )
                return send_chat_reply(message, reply)

        # ----------------------------------------------------
        # EXPLICIT FLIGHT BOOKING REQUEST
        # ----------------------------------------------------

        is_flight_booking = (
            requested_flight is not None
            and origin is not None
            and destination is not None
            and any(word in message_lower for word in ("book", "booking", "reserve"))
        )

        if is_flight_booking:
            connection = get_db_connection()
            try:
                flight = connection.execute(
                    """
                    SELECT *
                    FROM flights
                    WHERE UPPER(flight_number) = ?
                    LIMIT 1
                    """,
                    (requested_flight,)
                ).fetchone()
            finally:
                connection.close()

            if flight:
                flight_data = dict(flight)

                db_origin = clean_city_name(flight_data.get("origin", "")).casefold()
                db_destination = clean_city_name(flight_data.get("destination", "")).casefold()

                # Match city names or their airport codes.
                origin_matches = (
                    db_origin == origin.casefold()
                    or db_origin == str(city_to_iata(origin) or "").casefold()
                )
                destination_matches = (
                    db_destination == destination.casefold()
                    or db_destination == str(city_to_iata(destination) or "").casefold()
                )

                if origin_matches and destination_matches:
                    booking_state.clear()
                    booking_state["origin"] = flight_data.get("origin")
                    booking_state["destination"] = flight_data.get("destination")
                    booking_state["flights"] = [flight_data]
                    booking_state["selected_flight"] = flight_data
                    booking_state["step"] = "name"

                    session["last_searched_flight"] = flight_data

                    reply = (
                        f"Great! Flight {requested_flight} from "
                        f"{origin} to {destination} is selected.\n\n"
                        "Please enter the passenger name."
                    )
                    return send_chat_reply(message, reply)

                reply = (
                    f"I found flight {requested_flight}, but its saved route "
                    f"({flight_data.get('origin')} to {flight_data.get('destination')}) "
                    f"does not match {origin} to {destination}. "
                    "Please check the flight details."
                )
                return send_chat_reply(message, reply)

            # If flight number is not in local DB, let the agent handle it.
            print("Requested flight number not found in local database:", requested_flight)

        # ----------------------------------------------------
        # AI AGENT
        # ----------------------------------------------------

        is_pnr_status_query = (
            "pnr" in message_lower
            and any(word in message_lower for word in ("check", "status", "details"))
        )

        agent_reply = None

        if not is_pnr_status_query:
            try:
                raw_agent_reply = run_agent(message)
                agent_reply = normalize_text_response(raw_agent_reply)
                print("Agent response type:", type(raw_agent_reply).__name__)
            except Exception as agent_error:
                app.logger.exception("AI agent failed")
                agent_reply = None

        if agent_reply and not agent_reply.casefold().startswith("i'm not sure"):
            return send_chat_reply(message, agent_reply)

        # ----------------------------------------------------
        # LOCAL DATABASE ROUTE SEARCH
        # ----------------------------------------------------

        if origin and destination:
            flight = find_flight_by_route(origin, destination)

            if flight:
                flight_data = dict(flight)
                session["last_searched_flight"] = flight_data

                reply = (
                    f"Flight {flight_data.get('flight_number', 'N/A')} "
                    f"is available from {flight_data.get('origin', origin)} "
                    f"to {flight_data.get('destination', destination)}. "
                    f"Departure: {flight_data.get('departure_time', 'Not available')}. "
                    f"Arrival: {flight_data.get('arrival_time', 'Not available')}."
                )
                return send_chat_reply(message, reply)

        # ----------------------------------------------------
        # FAQ
        # ----------------------------------------------------

        faq_answer = search_faq(message)
        if faq_answer:
            return send_chat_reply(message, faq_answer)

        # ----------------------------------------------------
        # RAG
        # ----------------------------------------------------

        history = session.get("history", [])
        if not isinstance(history, list):
            history = []

        history.append({"role": "user", "content": message})

        try:
            raw_rag_reply = ask_rag(message)
            rag_reply = normalize_text_response(raw_rag_reply)
        except Exception:
            app.logger.exception("RAG pipeline failed")
            rag_reply = None

        if not rag_reply:
            rag_reply = (
                "I couldn't find a reliable answer. Please try rephrasing "
                "your question or use the Search Flights page."
            )

        history.append({"role": "assistant", "content": rag_reply})
        session["history"] = history[-20:]

        return send_chat_reply(message, rag_reply)

    except Exception:
        app.logger.exception("Chat endpoint failed")
        return jsonify({
            "reply": "Sorry, I'm having trouble processing your request right now."
        }), 500


# ============================================================
# RUN FLASK
# ============================================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )
