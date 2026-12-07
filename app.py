
from flask import Flask, jsonify, render_template, request, session
from flask_cors import CORS
from dotenv import load_dotenv
from mongodb_connection import connect_mongodb
from agent.agent import run_agent, booking_state
from rag.rag_pipeline import ask_rag, GeminiTemporaryError
import uuid
import airportsdata
import os
import sqlite3
import random
import string
import re
import requests

from datetime import datetime


# ============================================================
# ENVIRONMENT
# ============================================================

load_dotenv()

mongo_db = connect_mongodb()

chat_collection = (
    mongo_db["chat_history"]
    if mongo_db is not None
    else None
)
# ============================================================
# FLASK APP
# ============================================================

app = Flask(__name__)

CORS(app)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "airline-ai-secret-key"
)


# ============================================================
# DATABASE
# ============================================================

DATABASE = "airline.db"

def save_chat_to_mongodb(user_message, ai_response):

    if chat_collection is None:
        print("MongoDB is not available.")
        return

    try:
        if "session_id" not in session:
            session["session_id"] = uuid.uuid4().hex

        session_id = session["session_id"]

        chat_collection.update_one(
            {"session_id": session_id},
            {
                "$push": {
                    "messages": {
                        "$each": [
                            {
                                "role": "user",
                                "content": user_message,
                                "timestamp": datetime.now()
                            },
                            {
                                "role": "assistant",
                                "content": ai_response,
                                "timestamp": datetime.now()
                            }
                        ]
                    }
                },
                "$setOnInsert": {
                    "created_at": datetime.now()
                },
                "$set": {
                    "updated_at": datetime.now()
                }
            },
            upsert=True
        )

        print("Chat saved to MongoDB successfully!")

    except Exception as error:
        print("MongoDB chat saving failed:", error)

def get_db_connection():

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    return connection


# ============================================================
# WORLDWIDE AIRPORT DATABASE
# ============================================================

try:

    AIRPORT_DATABASE = airportsdata.load("IATA")

    print(
        "Airport database loaded:",
        len(AIRPORT_DATABASE),
        "airports"
    )

except Exception as error:

    print("Airport database loading failed:", error)

    AIRPORT_DATABASE = {}


# ============================================================
# FAQ
# ============================================================

def load_faq():

    with open(
        "data/faq.txt",
        "r",
        encoding="utf-8"
    ) as file:

        return file.read()


def search_faq(question):

    faq = load_faq()

    question_words = question.lower().split()

    faq_lines = faq.splitlines()

    for i, line in enumerate(faq_lines):

        if line.startswith("Q:"):

            faq_question = line[2:].strip().lower()

            if all(
                word in faq_question
                for word in question_words
            ):

                if i + 1 < len(faq_lines):

                    return faq_lines[i + 1]

    return None


# ============================================================
# GENERATE PNR
# ============================================================

def generate_pnr():

    characters = string.ascii_uppercase + string.digits

    return "".join(
        random.choices(characters, k=6)
    )


# ============================================================
# FIND FLIGHT BY ROUTE
# ============================================================

def find_flight_by_route(origin, destination):

    connection = get_db_connection()

    flight = connection.execute("""

        SELECT *
        FROM flights

        WHERE LOWER(origin) = LOWER(?)
        AND LOWER(destination) = LOWER(?)

    """, (
        origin,
        destination
    )).fetchone()

    connection.close()

    return flight


# ============================================================
# FIND BOOKING BY PNR
# ============================================================

def find_booking_by_pnr(pnr):

    connection = get_db_connection()

    booking = connection.execute("""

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

        WHERE bookings.pnr = ?

    """, (pnr,)).fetchone()

    connection.close()

    return booking


# ============================================================
# CALCULATE REFUND
# ============================================================

def calculate_refund(booking):

    if booking["booking_status"] == "Cancelled":

        return 5000

    return 0


# ============================================================
# HOME
# ============================================================

@app.route("/")
def home():

    return render_template("index.html")


# ============================================================
# GET ALL FLIGHTS FROM SQLITE
# ============================================================

@app.route("/flights")
def flights():

    connection = get_db_connection()

    records = connection.execute(
        "SELECT * FROM flights"
    ).fetchall()

    connection.close()

    return jsonify([
        dict(record)
        for record in records
    ])


# ============================================================
# SEARCH REAL-TIME FLIGHTS
# ============================================================

@app.route("/search-flights")
def search_flights_api():

    origin = request.args.get(
        "origin",
        ""
    ).strip()

    destination = request.args.get(
        "destination",
        ""
    ).strip()

    if not origin or not destination:

        return jsonify({
            "error": "Origin and destination are required."
        }), 400

    try:

        from flight_api.flight_service import search_flights

        results = search_flights(
            origin,
            destination
        )

        return jsonify(results)

    except Exception as error:

        print("Flight search error:", error)

        return jsonify({
            "error": str(error)
        }), 500


# ============================================================
# WORLDWIDE AIRPORT AUTOCOMPLETE API
# ============================================================

@app.route("/api/airports", methods=["GET"])
def search_airports():

    query = request.args.get(
        "q",
        ""
    ).strip().casefold()

    # Allow suggestions from the very first character.
    if not query:

        return jsonify([])

    if not AIRPORT_DATABASE:

        return jsonify({
            "error": "Airport database is not available."
        }), 500

    results = []

    for code, airport in AIRPORT_DATABASE.items():

        name = str(
            airport.get("name") or ""
        ).strip()

        city = str(
            airport.get("city") or ""
        ).strip()

        country = str(
            airport.get("country") or ""
        ).strip()

        state = str(
            airport.get("subd") or ""
        ).strip()

        icao = str(
            airport.get("icao") or ""
        ).strip()

        iata = str(code).strip().upper()

        # Search across all airport information.
        searchable_fields = [
            name.casefold(),
            city.casefold(),
            country.casefold(),
            state.casefold(),
            iata.casefold(),
            icao.casefold()
        ]

        if not any(
            query in field
            for field in searchable_fields
        ):

            continue

        # Rank the best matches first.
        if iata.casefold().startswith(query):

            priority = 0

        elif city.casefold().startswith(query):

            priority = 1

        elif name.casefold().startswith(query):

            priority = 2

        elif state.casefold().startswith(query):

            priority = 3

        elif country.casefold().startswith(query):

            priority = 4

        else:

            priority = 5

        results.append({

            "name": name,

            "city": city,

            "country": country,

            "state": state,

            "iata": iata,

            "icao": icao,

            "label": f"{city or name} - {name} ({iata})",

            "priority": priority

        })

    # Sort by relevance.
    results.sort(
        key=lambda item: (
            item["priority"],
            item["city"].casefold(),
            item["name"].casefold()
        )
    )

    # Remove internal sorting priority.
    for item in results:

        item.pop("priority", None)

    # Return the best 20 matches.
    return jsonify(results[:20])


# ============================================================
# GET ALL CUSTOMERS
# ============================================================

@app.route("/customers")
def customers():

    connection = get_db_connection()

    records = connection.execute(
        "SELECT * FROM customers"
    ).fetchall()

    connection.close()

    return jsonify([
        dict(record)
        for record in records
    ])


# ============================================================
# GET ALL BOOKINGS
# ============================================================

@app.route("/bookings")
def bookings():

    connection = get_db_connection()

    records = connection.execute("""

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

    """).fetchall()

    connection.close()

    return jsonify([
        dict(record)
        for record in records
    ])


# ============================================================
# FLIGHT STATUS MONITORING
# ============================================================

@app.route("/api/flight-monitor", methods=["GET"])
def flight_monitor():

    connection = get_db_connection()

    records = connection.execute("""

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

    """).fetchall()

    connection.close()

    return jsonify([
        dict(record)
        for record in records
    ])


# ============================================================
# UPDATE FLIGHT STATUS MONITOR
# ============================================================

@app.route("/api/flight-monitor/update", methods=["POST"])
def update_flight_monitor():

    data = request.get_json(silent=True) or {}

    booking_id = data.get("booking_id")

    current_status = data.get("current_status")

    notification_status = data.get(
        "notification_status",
        "Not Sent"
    )

    if not booking_id or not current_status:

        return jsonify({

            "error": (
                "booking_id and current_status are required"
            )

        }), 400

    connection = get_db_connection()

    connection.execute("""

        UPDATE flight_status_monitor

        SET

            previous_status = ?,
            current_status = ?,
            last_notified = ?,
            notification_status = ?

        WHERE booking_id = ?

    """, (

        current_status,

        current_status,

        datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),

        notification_status,

        booking_id

    ))

    connection.commit()

    connection.close()

    return jsonify({

        "message": "Flight monitor updated successfully",

        "booking_id": booking_id,

        "current_status": current_status,

        "notification_status": notification_status

    })


# ============================================================
# CREATE BOOKING
# ============================================================

@app.route("/create-booking", methods=["POST"])
def create_booking():

    data = request.get_json(silent=True) or {}

    customer_id = data.get("customer_id")

    flight_id = data.get("flight_id")

    if not customer_id or not flight_id:

        return jsonify({

            "error": (
                "customer_id and flight_id are required"
            )

        }), 400

    connection = get_db_connection()

    customer = connection.execute(

        "SELECT * FROM customers WHERE customer_id = ?",

        (customer_id,)

    ).fetchone()

    if customer is None:

        connection.close()

        return jsonify({
            "error": "Customer not found"
        }), 404

    flight = connection.execute(

        "SELECT * FROM flights WHERE flight_id = ?",

        (flight_id,)

    ).fetchone()

    if flight is None:

        connection.close()

        return jsonify({
            "error": "Flight not found"
        }), 404

    pnr = generate_pnr()

    booking_date = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    cursor = connection.execute("""

        INSERT INTO bookings

        (

            customer_id,
            flight_id,
            booking_status,
            pnr,
            booking_date

        )

        VALUES (?, ?, ?, ?, ?)

    """, (

        customer_id,

        flight_id,

        "Confirmed",

        pnr,

        booking_date

    ))

    booking_id = cursor.lastrowid

    connection.commit()

    booking = connection.execute("""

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

    """, (booking_id,)).fetchone()

    connection.close()

    return jsonify({

        "booking_id": booking["booking_id"],

        "pnr": booking["pnr"],

        "customer": booking["name"],

        "flight": booking["flight_number"],

        "from": booking["origin"],

        "to": booking["destination"],

        "status": booking["booking_status"]

    })


# ============================================================
# GET BOOKING BY PNR
# ============================================================

@app.route("/booking/<pnr>")
def get_booking_by_pnr(pnr):

    booking = find_booking_by_pnr(
        pnr.upper()
    )

    if booking is None:

        return jsonify({
            "error": "Booking not found"
        }), 404

    return jsonify({

        "booking_id": booking["booking_id"],

        "pnr": booking["pnr"],

        "booking_date": booking["booking_date"],

        "customer": booking["name"],

        "email": booking["email"],

        "phone": booking["phone"],

        "flight": booking["flight_number"],

        "from": booking["origin"],

        "to": booking["destination"],

        "status": booking["booking_status"]

    })


# ============================================================
# CANCEL BOOKING
# ============================================================

@app.route("/cancel-booking/<pnr>", methods=["POST"])
def cancel_booking(pnr):

    connection = get_db_connection()

    booking = connection.execute("""

        SELECT *
        FROM bookings
        WHERE pnr = ?

    """, (pnr.upper(),)).fetchone()

    if booking is None:

        connection.close()

        return jsonify({
            "error": "Booking not found"
        }), 404

    connection.execute("""

        UPDATE bookings

        SET booking_status = ?

        WHERE pnr = ?

    """, (
        "Cancelled",
        pnr.upper()
    ))

    connection.commit()

    connection.close()

    return jsonify({

        "message": "Booking cancelled successfully",

        "pnr": pnr.upper(),

        "status": "Cancelled"

    })


# ============================================================
# SEND CHAT LOG TO N8N
# ============================================================

def send_chat_log_to_n8n(user_message, ai_response):
    try:
        webhook_url = os.getenv("N8N_CHAT_WEBHOOK_URL")

        if not webhook_url:
            print("N8N chat webhook URL is not configured.")
            return

        payload = {
            "user_message": user_message,
            "ai_response": ai_response
        }

        response = requests.post(
            webhook_url,
            json=payload,
            timeout=10
        )

        print("Chat log sent to n8n:", response.status_code)

    except Exception as error:
        print("N8N chat logging failed:", error)

def save_chat_to_mongodb(user_message, ai_response):
    global mongo_db, chat_collection

    if chat_collection is None:
        print("MongoDB unavailable. Retrying connection...")

        mongo_db = connect_mongodb()

        if mongo_db is None:
            print("MongoDB is still unavailable.")
            return

        chat_collection = mongo_db["chat_history"]

    try:
        if "session_id" not in session:
            session["session_id"] = uuid.uuid4().hex

        session_id = session["session_id"]

        chat_collection.update_one(
            {"session_id": session_id},
            {
                "$push": {
                    "messages": {
                        "$each": [
                            {
                                "role": "user",
                                "content": user_message,
                                "timestamp": datetime.now()
                            },
                            {
                                "role": "assistant",
                                "content": ai_response,
                                "timestamp": datetime.now()
                            }
                        ]
                    }
                },
                "$setOnInsert": {
                    "created_at": datetime.now()
                },
                "$set": {
                    "updated_at": datetime.now()
                }
            },
            upsert=True
        )

        print("Chat saved to MongoDB successfully!")

    except Exception as error:
        print("MongoDB chat saving failed:", error)



# ============================================================
# CHAT
# ============================================================

@app.route("/chat", methods=["POST"])
def chat():

    try:

        data = request.get_json(silent=True) or {}

        message = data.get(
            "message",
            ""
        ).strip()

        if not message:

            return jsonify({
                "reply": "Please enter a message."
            }), 400

        print("User message:", message)
        if "session_id" not in session:
            session["session_id"] = uuid.uuid4().hex


        # ----------------------------------------------------
        # BOOK PREVIOUSLY SEARCHED FLIGHT
        # ----------------------------------------------------

        import re

        booking_match = re.search(
            r"\bbook\s*(?:this\s+)?(?:flight\s*)?([A-Z0-9]*\d[A-Z0-9]*)\b",
            message,
            re.IGNORECASE
        )

        if booking_match:

            requested_flight = booking_match.group(1).upper()

            last_flight = session.get("last_searched_flight")

            if (
                last_flight
                and last_flight.get("flight_number", "").upper()
                == requested_flight
            ):

                booking_state.clear()

                booking_state["origin"] = last_flight["origin"]

                booking_state["destination"] = last_flight["destination"]

                booking_state["flights"] = [last_flight]

                booking_state["selected_flight"] = last_flight

                booking_state["step"] = "name"

                reply = (
                    f"Great! You selected flight {requested_flight} "
                    f"from {last_flight['origin']} "
                    f"to {last_flight['destination']}.\n\n"
                    "Please enter the passenger name."
                )

                save_chat_to_mongodb(message, reply)
                send_chat_log_to_n8n(message, reply)

                return jsonify({"reply": reply})
        # ----------------------------------------------------
        # AI AGENT
        # ----------------------------------------------------

        is_pnr_status_query = (
            "pnr" in message.lower()
            and any(
                word in message.lower()
                for word in ["check", "status", "details"]
            )
        )

        agent_reply = None if is_pnr_status_query else run_agent(message)

        if (
            agent_reply
            and not agent_reply.startswith("I'm not sure")
        ):
            save_chat_to_mongodb(message, agent_reply)
            send_chat_log_to_n8n(
                message,
                agent_reply
            )

            return jsonify({
                "reply": agent_reply
            })

        # ----------------------------------------------------
        # FAQ
        # ----------------------------------------------------

        try:

            faq_answer = search_faq(message)

            if faq_answer:
                save_chat_to_mongodb(message, faq_answer)

                send_chat_log_to_n8n(
                    message,
                    faq_answer
                )
                return jsonify({
                    "reply": faq_answer
                })

        except Exception as error:

            print("FAQ error:", error)

        # ----------------------------------------------------
        # PNR DETECTION
        # ----------------------------------------------------

        import re

        def extract_pnr(message):
            match = re.search(
                r'\bPNR\b\s*(?:number|no\.?)?\s*[:#-]?\s*([A-Z0-9]{5,10})\b',
                message,
                re.IGNORECASE
            )

            if match:
                pnr = match.group(1).upper()

                if pnr not in ["STATUS", "TICKET", "NUMBER"]:
                    return pnr

            return None

        # ----------------------------------------------------
        # ROUTE DETECTION
        # ----------------------------------------------------

        route_match = re.search(

            r"from\s+([A-Za-z ]+?)\s+to\s+([A-Za-z ]+?)(?:\?|$)",

            message,

            re.IGNORECASE

        )

        flight = None

        origin = None

        destination = None

        if route_match:

            origin = route_match.group(1).strip()

            destination = route_match.group(2).strip()

            flight = find_flight_by_route(
                origin,
                destination
            )

        # ----------------------------------------------------
        # BOOKING LOOKUP
        # ----------------------------------------------------

        
        pnr = extract_pnr(message)

        booking = None

        if pnr:
            booking = find_booking_by_pnr(pnr)

        if pnr and booking is None:
            reply = (
                "Sorry, I could not find a booking "
                f"with PNR {pnr}."
            )

            save_chat_to_mongodb(message, reply)
            send_chat_log_to_n8n(message, reply)

            return jsonify({"reply": reply})


        # ----------------------------------------------------
        # REFUND
        # ----------------------------------------------------

        is_refund_query = any(

            word in message.lower()

            for word in [

                "refund",
                "money back",
                "reimbursement",
                "get my money",
                "return my money"

            ]

        )

        if is_refund_query and booking:

            refund_amount = calculate_refund(booking)

            reply = (
                f"Booking {booking['pnr']} is "
                f"{booking['booking_status']}. "
                f"Your refund amount is ₹{refund_amount}."
            )

            save_chat_to_mongodb(message, reply)
            send_chat_log_to_n8n(message, reply)

            return jsonify({"reply": reply})

        # ----------------------------------------------------
        # BOOKING STATUS
        # ----------------------------------------------------

        if (
            pnr
            and booking
            and any(
                word in message.lower()
                for word in ["check", "status", "details"]
            )
        ):

            reply = (
                f"Booking {booking['pnr']} is "
                f"{booking['booking_status']}. "
                f"Passenger: {booking['name']}. "
                f"Flight: {booking['flight_number']} "
                f"from {booking['origin']} "
                f"to {booking['destination']}."
            )

            save_chat_to_mongodb(message, reply)
            send_chat_log_to_n8n(message, reply)

            return jsonify({"reply": reply})

        # ----------------------------------------------------
        # DATABASE FLIGHT SEARCH
        # ----------------------------------------------------

        if route_match and flight:

            flight_data = dict(flight)

            session["last_searched_flight"] = flight_data

            reply = (
                f"Flight {flight['flight_number']} "
                f"is available from {flight['origin']} "
                f"to {flight['destination']}. "
                f"Departure: {flight['departure_time']}. "
                f"Arrival: {flight['arrival_time']}."
            )

            save_chat_to_mongodb(message, reply)
            send_chat_log_to_n8n(message, reply)

            return jsonify({"reply": reply})

        if route_match and flight is None:

            reply = (
                f"Sorry, I could not find a database flight "
                f"from {origin} to {destination}."
            )

            save_chat_to_mongodb(message, reply)
            send_chat_log_to_n8n(message, reply)

            return jsonify({"reply": reply})

        # ----------------------------------------------------
        # CONVERSATION HISTORY
        # ----------------------------------------------------

        history = session.get(
            "history",
            []
        )

        history.append({

            "role": "user",

            "content": message

        })

        # ----------------------------------------------------
        # RAG
        # ----------------------------------------------------

        print("Searching knowledge base...")

        rag_reply = ask_rag(message)

        print("RAG response:", rag_reply)

        history.append({

            "role": "assistant",

            "content": rag_reply

        })

        session["history"] = history
        save_chat_to_mongodb(
            message,
            rag_reply
        )
        send_chat_log_to_n8n(
            message,
            rag_reply
        )
        
        return jsonify({
            "reply": rag_reply
        })

    except Exception as error:

        print("Chat error:", error)

        return jsonify({

            "reply": (

                "Sorry, I'm having trouble processing "

                "your request right now."

            )

        }), 500


# ============================================================
# RUN FLASK
# ============================================================

if __name__ == "__main__":

    app.run(

        debug=True,

        use_reloader=False

    )
