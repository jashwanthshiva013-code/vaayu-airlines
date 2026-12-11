from flask import Flask, jsonify, render_template, request, session
from flask_cors import CORS
from dotenv import load_dotenv
from mongodb_connection import connect_mongodb
from agent.agent import run_agent, booking_state
from rag.rag_pipeline import ask_rag
from datetime import datetime, timedelta
import uuid
import airportsdata
import os
import sqlite3
import random
import string
import re
import requests
from ticket_service import send_booking_ticket_email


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

    # Store the passenger name per booking, without changing customer records.
    columns = {
        row[1] for row in connection.execute("PRAGMA table_info(bookings)").fetchall()
    }
    if "passenger_name" not in columns:
        connection.execute("ALTER TABLE bookings ADD COLUMN passenger_name TEXT")
        connection.commit()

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
    print("VAAYU CHAT BOOKING ROUTER: ACTIVE")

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
                COALESCE(NULLIF(TRIM(bookings.passenger_name), ''), customers.name) AS name,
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

    # Fallback parser for common chatbot commands such as:
    # "I want to book flight 6E108 from Hyderabad to Chandigarh. Airline: IndiGo."
    if not match:
        match = re.search(
            r"\bfrom\s+(?P<origin>.+?)\s+\bto\s+"
            r"(?P<destination>.+?)"
            r"(?=\s*(?:[.!?,;]\s*)?(?:airline|flight\s*number)\s*:|[.!?]?\s*$)",
            message,
            re.IGNORECASE
        )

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
# FLIGHT SEARCH HELPERS
# ============================================================

def _route_iata(value):
    """Resolve city names, IATA codes and common airport-name labels."""
    text = clean_city_name(value).strip()
    if not text:
        return None

    code = city_to_iata(text)
    if code:
        return code.upper()

    upper = text.upper()
    if re.fullmatch(r"[A-Z]{3}", upper) and upper in AIRPORT_DATABASE:
        return upper

    normalized = re.sub(r"[^a-z0-9 ]+", " ", text.casefold())
    normalized = re.sub(r"\s+", " ", normalized).strip()

    airport_aliases = {
        "rajiv gandhi": "HYD",
        "hyderabad airport": "HYD",
        "chhatrapati shivaji": "BOM",
        "sahar international": "BOM",
        "mumbai airport": "BOM",
        "indira gandhi": "DEL",
        "delhi airport": "DEL",
        "kempegowda": "BLR",
        "bengaluru airport": "BLR",
        "chennai international": "MAA",
        "madras airport": "MAA",
        "netaji subhas": "CCU",
        "kolkata airport": "CCU",
    }
    for alias, iata in airport_aliases.items():
        if alias in normalized:
            return iata

    for iata, airport in AIRPORT_DATABASE.items():
        airport_name = str(airport.get("name") or "").casefold()
        airport_city = str(airport.get("city") or "").casefold()
        if normalized == airport_name or normalized == airport_city:
            return str(iata).upper()

    return None


def _local_flights_for_route(origin, destination, travel_date=None):
    """Search VAAYU's SQLite flights table before using an external API."""
    origin_code = _route_iata(origin)
    destination_code = _route_iata(destination)
    origin_text = clean_city_name(origin).casefold()
    destination_text = clean_city_name(destination).casefold()

    connection = get_db_connection()
    try:
        rows = connection.execute("SELECT * FROM flights").fetchall()
    finally:
        connection.close()

    results = []
    for row in rows:
        flight = dict(row)
        db_origin = str(flight.get("origin") or "").strip()
        db_destination = str(flight.get("destination") or "").strip()

        db_origin_code = _route_iata(db_origin)
        db_destination_code = _route_iata(db_destination)

        origin_matches = (
            (origin_code and db_origin_code == origin_code)
            or db_origin.casefold() == origin_text
        )
        destination_matches = (
            (destination_code and db_destination_code == destination_code)
            or db_destination.casefold() == destination_text
        )

        if not (origin_matches and destination_matches):
            continue

        departure = str(flight.get("departure_time") or "")
        if travel_date and not departure.startswith(travel_date):
            continue

        flight["origin_iata"] = db_origin_code or origin_code or ""
        flight["destination_iata"] = db_destination_code or destination_code or ""
        flight["origin_city"] = (
            AIRPORT_DATABASE.get(flight["origin_iata"], {}).get("city")
            or db_origin
        )
        flight["destination_city"] = (
            AIRPORT_DATABASE.get(flight["destination_iata"], {}).get("city")
            or db_destination
        )
        flight["airline"] = flight.get("airline") or "VAAYU AIRLINES"
        flight["status"] = flight.get("status") or "Available"
        results.append(flight)

    results.sort(key=lambda item: str(item.get("departure_time") or "9999"))
    return results


def ensure_demo_flight_schema():
    """Add a demo marker without recreating or deleting any existing tables."""
    connection = get_db_connection()
    try:
        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(flights)").fetchall()
        }
        if "is_demo" not in columns:
            connection.execute(
                "ALTER TABLE flights ADD COLUMN is_demo INTEGER NOT NULL DEFAULT 0"
            )
            connection.commit()
    finally:
        connection.close()


def create_demo_flights(origin, destination, travel_date):
    """Create deterministic, clearly marked, bookable demo flights for one route/date."""
    if not travel_date:
        return []

    try:
        travel_day = datetime.strptime(travel_date, "%Y-%m-%d").date()
    except ValueError:
        return []

    if travel_day < datetime.now().date():
        return []

    ensure_demo_flight_schema()

    origin_name = clean_city_name(origin)
    destination_name = clean_city_name(destination)
    origin_code = _route_iata(origin) or re.sub(r"[^A-Z]", "", origin.upper())[:3]
    destination_code = _route_iata(destination) or re.sub(r"[^A-Z]", "", destination.upper())[:3]
    if not origin_name or not destination_name or not origin_code or not destination_code:
        return []

    schedule = [("06:30", 105), ("12:15", 120), ("18:45", 130)]
    connection = get_db_connection()
    try:
        # IMMEDIATE serializes concurrent requests, so the same search cannot
        # insert duplicate demo rows at the same time.
        connection.execute("BEGIN IMMEDIATE")
        for index, (departure_clock, duration_minutes) in enumerate(schedule, start=1):
            flight_number = (
                f"DM{origin_code}{destination_code}{travel_day.strftime('%y%m%d')}{index:02d}"
            )
            departure_dt = datetime.strptime(
                f"{travel_date} {departure_clock}", "%Y-%m-%d %H:%M"
            )
            arrival_dt = departure_dt + timedelta(minutes=duration_minutes)
            departure_value = departure_dt.strftime("%Y-%m-%dT%H:%M:%S") + "+05:30"
            arrival_value = arrival_dt.strftime("%Y-%m-%dT%H:%M:%S") + "+05:30"

            existing = connection.execute(
                "SELECT flight_id FROM flights WHERE UPPER(flight_number) = UPPER(?) LIMIT 1",
                (flight_number,)
            ).fetchone()
            if existing is None:
                connection.execute(
                    """
                    INSERT INTO flights
                        (flight_number, origin, destination, departure_time, arrival_time, is_demo)
                    VALUES (?, ?, ?, ?, ?, 1)
                    """,
                    (
                        flight_number,
                        origin_name,
                        destination_name,
                        departure_value,
                        arrival_value
                    )
                )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    results = _local_flights_for_route(origin_name, destination_name, travel_date)
    for flight in results:
        flight["is_demo"] = bool(flight.get("is_demo", 0))
        if flight["is_demo"]:
            flight["airline"] = "VAAYU AIRLINES (DEMO)"
            flight["status"] = "Demo Schedule"
            flight["demo_notice"] = "Simulated schedule only — not real airline availability."
    return results


# ============================================================
# SEARCH FLIGHTS
# ============================================================

@app.route("/search-flights")
def search_flights_api():
    origin = request.args.get("origin", "").strip()
    destination = request.args.get("destination", "").strip()
    travel_date = request.args.get("date", "").strip()

    if not origin or not destination:
        return jsonify({"error": "Origin and destination are required."}), 400

    if travel_date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", travel_date):
        return jsonify({"error": "Travel date must use YYYY-MM-DD format."}), 400

    if travel_date:
        try:
            datetime.strptime(travel_date, "%Y-%m-%d")
        except ValueError:
            return jsonify({"error": "Please enter a valid travel date."}), 400

    try:
        # 1. Ask Aviationstack first so existing SQLite records cannot hide
        # genuine API results. The current /flights endpoint provides live/
        # current flight data; it is not a future-date timetable endpoint.
        try:
            from flight_api.flight_service import search_flights
            external_results = search_flights(origin, destination)
        except Exception as api_error:
            app.logger.warning("Aviationstack request failed: %s", api_error)
            external_results = []

        if isinstance(external_results, dict) and external_results.get("error"):
            app.logger.warning(
                "Aviationstack returned an error: %s",
                external_results["error"]
            )
            external_results = []

        if not isinstance(external_results, list):
            external_results = []

        # If a travel date was supplied, only accept API records whose
        # departure timestamp explicitly matches that date. Do not treat
        # undated live records as flights for a different/future date.
        if travel_date:
            external_results = [
                item for item in external_results
                if isinstance(item, dict)
                and str(item.get("departure_time") or "").startswith(travel_date)
            ]

        if external_results:
            for item in external_results:
                item["source"] = "Aviationstack"
                item["is_demo"] = False

            app.logger.info(
                "Returning %s real Aviationstack flights for %s -> %s",
                len(external_results), origin, destination
            )
            return jsonify(external_results)

        # 2. If Aviationstack has no matching result, use existing VAAYU
        # database flights. Keep the date filter for date-specific searches.
        local_results = _local_flights_for_route(
            origin, destination, travel_date or None
        )

        if local_results:
            for item in local_results:
                item["source"] = (
                    "VAAYU DEMO DATABASE"
                    if bool(item.get("is_demo", 0))
                    else "VAAYU DATABASE"
                )
                item["is_demo"] = bool(item.get("is_demo", 0))

            app.logger.info(
                "Returning %s local fallback flights for %s -> %s",
                len(local_results), origin, destination
            )
            return jsonify(local_results)

        # 3. Keep the existing bookable demo fallback as the final option.
        demo_results = create_demo_flights(origin, destination, travel_date)
        if demo_results:
            app.logger.info(
                "Returning %s clearly marked demo flights for %s -> %s on %s",
                len(demo_results), origin, destination, travel_date
            )
        return jsonify(demo_results)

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
                COALESCE(NULLIF(TRIM(bookings.passenger_name), ''), customers.name) AS passenger_name,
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

        passenger_name = str(data.get("passenger_name") or customer["name"]).strip()
        if not passenger_name:
            return jsonify({"error": "Passenger name is required."}), 400

        pnr = generate_pnr()
        booking_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor = connection.execute(
            """
            INSERT INTO bookings
                (customer_id, flight_id, booking_status, pnr, booking_date, passenger_name)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (customer_id, flight_id, "Confirmed", pnr, booking_date, passenger_name)
        )
        booking_id = cursor.lastrowid
        connection.commit()

        booking_row = connection.execute(
            """
            SELECT
                bookings.booking_id,
                bookings.pnr,
                bookings.booking_date,
                bookings.booking_status,
                COALESCE(NULLIF(TRIM(bookings.passenger_name), ''), customers.name) AS passenger_name,
                customers.email,
                customers.phone,
                flights.flight_number,
                flights.origin,
                flights.destination,
                flights.departure_time,
                flights.arrival_time
            FROM bookings
            JOIN customers
                ON bookings.customer_id = customers.customer_id
            JOIN flights
                ON bookings.flight_id = flights.flight_id
            WHERE bookings.booking_id = ?
            """,
            (booking_id,)
        ).fetchone()

        booking_data = dict(booking_row)
    finally:
        connection.close()

    email_result = {"success": False, "message": "Email was not sent."}
    try:
        email_result = send_booking_ticket_email(booking_data)
    except Exception:
        app.logger.exception("Could not send booking ticket PDF through n8n")

    return jsonify({
        "booking_id": booking_data["booking_id"],
        "pnr": booking_data["pnr"],
        "customer": booking_data["passenger_name"],
        "email": booking_data["email"],
        "flight": booking_data["flight_number"],
        "from": booking_data["origin"],
        "to": booking_data["destination"],
        "status": booking_data["booking_status"],
        "email_sent": bool(email_result.get("success")),
        "email_message": email_result.get("message", "Email workflow called.")
    })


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
                COALESCE(NULLIF(TRIM(b.passenger_name), ''), c.name) AS passenger_name,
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
              AND NOT EXISTS (
                  SELECT 1
                  FROM bookings AS newer
                  WHERE UPPER(TRIM(newer.pnr)) = UPPER(TRIM(b.pnr))
                    AND newer.booking_id > b.booking_id
                    AND newer.customer_id = b.customer_id
              )
            ORDER BY b.booking_id DESC
            LIMIT 1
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
            r"\b(?:flight\s*)?([A-Z0-9]{2,3}\d{2,5}[A-Z]?)\b",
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

        if booking_match and not (origin and destination) and not isinstance(data.get("selected_flight"), dict):
            requested_booking_flight = booking_match.group(1).upper()
            last_flight = session.get("last_searched_flight")

            if isinstance(last_flight, dict):
                last_flight_number = str(last_flight.get("flight_number") or "").upper()

                if last_flight_number == requested_booking_flight:
                    # The last result came from VAAYU's flight search. Reuse it;
                    # do not require a second database/API lookup before booking.
                    return send_chat_reply(
                        message,
                        start_passenger_details(last_flight)
                    )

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
        # BOOKING REQUESTS: USE FLIGHT DATA, NOT THE FAQ/RAG BOT
        # ----------------------------------------------------

        selected_flight_payload = data.get("selected_flight")
        booking_intent = bool(
            re.search(
                r"\b(?:book|booking|reserve|reservation)\b|continue\s+to\s+booking",
                message_lower,
                re.IGNORECASE
            )
        )

        def route_matches(flight_data, requested_origin, requested_destination):
            saved_origin = (
                flight_data.get("origin_city")
                or flight_data.get("origin")
                or flight_data.get("from")
                or ""
            )
            saved_destination = (
                flight_data.get("destination_city")
                or flight_data.get("destination")
                or flight_data.get("to")
                or ""
            )
            wanted_origin_code = _route_iata(requested_origin)
            wanted_destination_code = _route_iata(requested_destination)
            saved_origin_code = _route_iata(saved_origin)
            saved_destination_code = _route_iata(saved_destination)

            origin_ok = (
                bool(wanted_origin_code and saved_origin_code == wanted_origin_code)
                or clean_city_name(saved_origin).casefold() == clean_city_name(requested_origin).casefold()
            )
            destination_ok = (
                bool(wanted_destination_code and saved_destination_code == wanted_destination_code)
                or clean_city_name(saved_destination).casefold() == clean_city_name(requested_destination).casefold()
            )
            return origin_ok and destination_ok

        def start_passenger_details(flight_data):
            normalized_flight = dict(flight_data)
            normalized_flight["flight_number"] = str(
                normalized_flight.get("flight_number") or ""
            ).strip().upper()
            normalized_flight["origin"] = (
                normalized_flight.get("origin_city")
                or normalized_flight.get("origin")
                or normalized_flight.get("from")
            )
            normalized_flight["destination"] = (
                normalized_flight.get("destination_city")
                or normalized_flight.get("destination")
                or normalized_flight.get("to")
            )
            booking_state.clear()
            booking_state["origin"] = normalized_flight.get("origin")
            booking_state["destination"] = normalized_flight.get("destination")
            booking_state["flights"] = [normalized_flight]
            booking_state["selected_flight"] = normalized_flight
            booking_state["step"] = "name"
            session["last_searched_flight"] = normalized_flight
            return (
                f"Great! Flight {normalized_flight['flight_number']} is selected "
                f"from {normalized_flight['origin']} to {normalized_flight['destination']}.\n\n"
                "Please enter the passenger name."
            )

        # Handle short confirmations for the flight shown in the previous
        # assistant message ("book it", "yes", "confirm", etc.).
        confirmation_phrases = {
            "book it", "book this", "book this flight", "yes", "yes book it",
            "yeah", "yep", "confirm", "confirm booking", "proceed",
            "continue", "okay", "ok"
        }
        is_booking_confirmation = (
            message_lower.strip() in confirmation_phrases
            or bool(re.fullmatch(
                r"(?:yes|yeah|yep|ok|okay)[.! ]+(?:book it|confirm|proceed)?",
                message_lower.strip()
            ))
        )

        if is_booking_confirmation:
            last_flight = session.get("last_searched_flight")
            if isinstance(last_flight, dict):
                last_number = str(last_flight.get("flight_number") or "").strip().upper()
                verified_last_flight = None

                if last_number:
                    connection = get_db_connection()
                    try:
                        row = connection.execute(
                            "SELECT * FROM flights WHERE UPPER(flight_number) = ? LIMIT 1",
                            (last_number,)
                        ).fetchone()
                        if row:
                            verified_last_flight = dict(row)
                    finally:
                        connection.close()

                if verified_last_flight:
                    return send_chat_reply(
                        message,
                        start_passenger_details(verified_last_flight)
                    )

            return send_chat_reply(
                message,
                "I need a selected flight first. Please search flights and choose one, "
                "then type 'book it'."
            )

        # A flight card sends its selected flight object directly. This avoids
        # asking Gemini to rediscover a flight that the user already selected.
        if booking_intent and isinstance(selected_flight_payload, dict):
            # A flight card is already a result returned by VAAYU's search page.
            # Use that exact selected record and proceed to passenger details.
            # Re-searching it through a second API can incorrectly reject valid
            # results (different airport-name formats, API availability, etc.).
            payload_number = str(selected_flight_payload.get("flight_number") or "").strip().upper()
            payload_origin = (
                selected_flight_payload.get("origin_city")
                or selected_flight_payload.get("origin")
                or selected_flight_payload.get("from")
                or origin
            )
            payload_destination = (
                selected_flight_payload.get("destination_city")
                or selected_flight_payload.get("destination")
                or selected_flight_payload.get("to")
                or destination
            )

            if payload_number and payload_origin and payload_destination:
                selected_record = dict(selected_flight_payload)
                selected_record["flight_number"] = payload_number
                selected_record["origin"] = payload_origin
                selected_record["destination"] = payload_destination
                return send_chat_reply(
                    message,
                    start_passenger_details(selected_record)
                )

            return send_chat_reply(
                message,
                "The selected flight details are incomplete. Please return to Search Flights and select the flight again."
            )

        # Text booking request with flight number + route.
        if booking_intent and requested_flight and origin and destination:
            matched_flight = None
            connection = get_db_connection()
            try:
                row = connection.execute(
                    "SELECT * FROM flights WHERE UPPER(flight_number) = ? LIMIT 1",
                    (requested_flight,)
                ).fetchone()
                if row and route_matches(dict(row), origin, destination):
                    matched_flight = dict(row)
            finally:
                connection.close()

            if matched_flight is None:
                try:
                    from agent.tools import search_external_flights
                    external = search_external_flights(origin, destination)
                    if isinstance(external, list):
                        for item in external:
                            if (
                                str(item.get("flight_number") or "").strip().upper() == requested_flight
                                and route_matches(item, origin, destination)
                            ):
                                matched_flight = dict(item)
                                break
                except Exception:
                    app.logger.exception("External flight lookup failed for booking request")

            if matched_flight:
                session["last_searched_flight"] = dict(matched_flight)
                return send_chat_reply(message, start_passenger_details(matched_flight))

            return send_chat_reply(
                message,
                f"I couldn't find flight {requested_flight} operating from {origin} to {destination}. "
                "Please check the flight number or search available flights."
            )

        # New route booking request without a flight number: search actual flight
        # records and either select the only match or ask which result to book.
        if booking_intent and origin and destination:
            route_flights = _local_flights_for_route(origin, destination)

            if not route_flights:
                try:
                    from agent.tools import search_external_flights
                    external = search_external_flights(origin, destination)
                    if isinstance(external, list):
                        route_flights = [dict(item) for item in external if isinstance(item, dict)]
                except Exception:
                    app.logger.exception("Flight search failed during chatbot booking")

            if airline and route_flights:
                airline_matches = [
                    item for item in route_flights
                    if airline.casefold() in str(item.get("airline") or "").casefold()
                ]
                if airline_matches:
                    route_flights = airline_matches

            if len(route_flights) == 1:
                session["last_searched_flight"] = dict(route_flights[0])
                return send_chat_reply(message, start_passenger_details(route_flights[0]))

            if len(route_flights) > 1:
                session["last_searched_flight"] = dict(route_flights[0])
                booking_state.clear()
                booking_state["origin"] = origin
                booking_state["destination"] = destination
                booking_state["flights"] = route_flights
                booking_state["step"] = "flight"
                options = [
                    f"{index}. {item.get('flight_number', 'Unknown')} - "
                    f"{item.get('airline', 'Airline')} - "
                    f"Departure: {item.get('departure_time', 'Not available')}"
                    for index, item in enumerate(route_flights[:8], start=1)
                ]
                return send_chat_reply(
                    message,
                    f"I found {len(route_flights)} flights from {origin} to {destination}:\n\n"
                    + "\n".join(options)
                    + "\n\nPlease enter the flight number you want to book."
                )

            return send_chat_reply(
                message,
                f"I couldn't find available flights from {origin} to {destination}. "
                "Try another route or use Search Flights to see current options."
            )

        # ----------------------------------------------------
        # FINAL BOOKING SAFETY ROUTER
        # Never send a clear flight-booking request to Gemini/RAG.
        # If a flight number is supplied, use the local flight table
        # to identify its saved route when the user omitted the route.
        # ----------------------------------------------------
        if booking_intent:
            if requested_flight and not (origin and destination):
                connection = get_db_connection()
                try:
                    row = connection.execute(
                        """
                        SELECT * FROM flights
                        WHERE UPPER(flight_number) = ?
                        LIMIT 1
                        """,
                        (requested_flight,)
                    ).fetchone()
                finally:
                    connection.close()

                if row:
                    flight_from_db = dict(row)
                    return send_chat_reply(
                        message,
                        start_passenger_details(flight_from_db)
                    )

                return send_chat_reply(
                    message,
                    f"I couldn't find flight {requested_flight} in the VAAYU flight records. "
                    "Please search flights and select an available flight."
                )

            if not requested_flight and not (origin and destination):
                return send_chat_reply(
                    message,
                    "Sure! I can help you book a flight. Please provide your source city and destination city, "
                    "or select a flight from Search Flights."
                )

        # ----------------------------------------------------
        # FINAL CHATBOT BOOKING GUARD
        # A clear booking command must never be sent to Gemini/RAG.
        # If the user supplies a flight number, verify it directly
        # against VAAYU's flight table and start passenger details.
        # ----------------------------------------------------

        if booking_intent:
            if requested_flight:
                connection = get_db_connection()
                try:
                    row = connection.execute(
                        "SELECT * FROM flights WHERE UPPER(flight_number) = ? LIMIT 1",
                        (requested_flight,)
                    ).fetchone()
                finally:
                    connection.close()

                if row:
                    flight_from_db = dict(row)
                    if origin and destination and not route_matches(
                        flight_from_db, origin, destination
                    ):
                        return send_chat_reply(
                            message,
                            f"Flight {requested_flight} is saved for "
                            f"{flight_from_db.get('origin')} to "
                            f"{flight_from_db.get('destination')}, not "
                            f"{origin} to {destination}. Please check the route."
                        )

                    return send_chat_reply(
                        message,
                        start_passenger_details(flight_from_db)
                    )

                # Do not pass an unresolved flight-booking request to RAG.
                return send_chat_reply(
                    message,
                    f"I couldn't find flight {requested_flight} in the available VAAYU flight records. "
                    "Please open Search Flights, choose an available flight, and click Book."
                )

            if origin and destination:
                route_flights = _local_flights_for_route(origin, destination)
                if len(route_flights) == 1:
                    return send_chat_reply(
                        message,
                        start_passenger_details(route_flights[0])
                    )

                if len(route_flights) > 1:
                    booking_state.clear()
                    booking_state["origin"] = origin
                    booking_state["destination"] = destination
                    booking_state["flights"] = route_flights
                    booking_state["step"] = "flight"
                    options = [
                        f"{index}. {item.get('flight_number', 'Unknown')} - "
                        f"{item.get('airline', 'Airline')} - "
                        f"Departure: {item.get('departure_time', 'Not available')}"
                        for index, item in enumerate(route_flights[:8], start=1)
                    ]
                    return send_chat_reply(
                        message,
                        f"I found flights from {origin} to {destination}:\\n\\n"
                        + "\\n".join(options)
                        + "\\n\\nPlease enter the flight number you want to book."
                    )

            return send_chat_reply(
                message,
                "I can help with the booking. Please select a flight from Search Flights "
                "or send its flight number and route, for example: "
                "'Book flight 6E108 from Hyderabad to Chandigarh.'"
            )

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
            # Remember a real flight number shown in the assistant's result.
            reply_flight_match = re.search(
                r"\b([A-Z0-9]{2,3}\d{2,5}[A-Z]?)\b",
                agent_reply,
                re.IGNORECASE
            )
            if reply_flight_match and re.search(
                r"\b(?:available|found|flight)\b",
                agent_reply,
                re.IGNORECASE
            ):
                reply_flight_number = reply_flight_match.group(1).upper()
                connection = get_db_connection()
                try:
                    row = connection.execute(
                        "SELECT * FROM flights WHERE UPPER(flight_number) = ? LIMIT 1",
                        (reply_flight_number,)
                    ).fetchone()
                    if row:
                        session["last_searched_flight"] = dict(row)
                finally:
                    connection.close()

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
