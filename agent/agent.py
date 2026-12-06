from datetime import datetime
import re
import requests
from flight_api.flight_service import get_airport_code
from agent.tools import (
    check_booking,
    search_flight,
    search_external_flights,
    search_knowledge,
    cancel_booking,
    check_refund,
    create_booking,
    get_or_create_flight,
    make_payment,
    create_pending_booking
)


# =========================================================
# BOOKING CONVERSATION MEMORY
# =========================================================

booking_state = {}
cancel_state = {}


# =========================================================
# EXTRACT PNR
# =========================================================

def extract_pnr(message):
    """
    Extract a 6-character PNR from the user's message.
    """

    message_upper = message.upper()

    # Look for PNR after words like PNR or BOOKING
    contextual_match = re.search(
        r"(?:PNR|BOOKING)\s*(?:IS|:)?\s*([A-Z0-9]{6})\b",
        message_upper
    )

    if contextual_match:
        return contextual_match.group(1)

    # Otherwise find 6-character codes
    matches = re.findall(
        r"\b[A-Z0-9]{6}\b",
        message_upper
    )

    # Ignore normal command words
    ignored_words = {
        "CANCEL",
        "BOOKING",
        "FLIGHT",
        "REFUND",
        "PLEASE"
    }

    for match in matches:
        if match not in ignored_words:
            return match

    return None


# =========================================================
# SEND COMPLETED BOOKING TO N8N
# =========================================================

def send_booking_completed_to_n8n(booking, payment_result):

    try:

        data = {
            "timestamp": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),

            "session_id": "booking-session",

            "user_name": booking["name"],

            "email": booking["email"],

            "phone": booking["phone"],

            "pnr": booking["pnr"],

            "flight_number": booking["flight_number"],

            "origin": booking["origin"],

            "destination": booking["destination"],

            "booking_status": booking["booking_status"],

            "payment_id": payment_result["payment_id"],

            "amount": payment_result["amount"]
        }

        response = requests.post(
            "https://vaaayu013.app.n8n.cloud/webhook-test/booking-email",
            json=data,
            timeout=10
        )

        print(
            "Booking completed data sent to n8n:",
            response.status_code
        )

    except Exception as e:

        print(
            "Booking completed webhook failed:",
            e
        )


# =========================================================
# INITIALIZE BOOKING FROM WEBSITE
# =========================================================

def initialize_booking_from_website(message):

    """
    Detect a booking request that already contains:

    - flight number
    - origin
    - destination

    Example:

    I want to book flight BZ154 from Hyderabad to Mumbai
    """

    match = re.search(
        r"book\s+(?:this\s+)?flight\s+([A-Z0-9]+)"
        r"\s+from\s+(.+?)"
        r"\s+to\s+(.+)$",
        message,
        re.IGNORECASE
    )

    if not match:
        return None

    flight_number = match.group(1).strip().upper()
    origin = match.group(2).strip()
    destination = match.group(3).strip()

    print("Website booking request detected")
    print("Flight:", flight_number)
    print("Origin:", origin)
    print("Destination:", destination)

    # -----------------------------------------------------
    # Search Aviationstack
    # -----------------------------------------------------

    external_flights = search_external_flights(
        origin,
        destination
    )

    selected_flight = None

    # Try to find exact flight number
    for flight in external_flights:

        current_number = (
            flight.get("flight_number") or ""
        ).upper()

        if current_number == flight_number:

            selected_flight = flight
            break

    # -----------------------------------------------------
    # If exact flight was not found in API,
    # try SQLite
    # -----------------------------------------------------

    if selected_flight is None:

        local_flight = search_flight(
            origin,
            destination
        )

        if local_flight:

            local_number = (
                local_flight.get("flight_number") or ""
            ).upper()

            if local_number == flight_number:

                selected_flight = {
                    "flight_number":
                        local_flight["flight_number"],

                    "airline":
                        local_flight.get(
                            "airline",
                            "Airline"
                        ),

                    "origin":
                        local_flight["origin"],

                    "destination":
                        local_flight["destination"],

                    "departure_time":
                        local_flight["departure_time"],

                    "arrival_time":
                        local_flight["arrival_time"]
                }

    # -----------------------------------------------------
    # Flight not found
    # -----------------------------------------------------

    if selected_flight is None:

        return (
            f"I could not find flight "
            f"{flight_number} from "
            f"{origin} to {destination}."
        )

    # -----------------------------------------------------
    # Store booking information
    # -----------------------------------------------------

    booking_state.clear()

    booking_state["origin"] = origin

    booking_state["destination"] = destination

    booking_state["flights"] = external_flights

    booking_state["selected_flight"] = selected_flight

    booking_state["step"] = "name"

    print(
        "Website booking initialized successfully."
    )

    return (
        f"Great! You selected flight "
        f"{selected_flight['flight_number']} "
        f"from {selected_flight['origin']} "
        f"to {selected_flight['destination']}.\n\n"
        f"Please enter the passenger name."
    )


# =========================================================
# MAIN AGENT
# =========================================================

def run_agent(message):

    """
    Main AI Agent router.
    """

    message = message.strip()

    message_lower = message.lower()


    # =====================================================
    # CANCEL BOOKING - WAITING FOR PNR
    # =====================================================

    if cancel_state.get("waiting_for_pnr"):

        pnr = extract_pnr(message)

        if pnr:

            result = cancel_booking(pnr)

            cancel_state.clear()

            if result:

                if result["status"] == "Already Cancelled":

                    return (
                        f"Booking {result['pnr']} "
                        f"is already cancelled."
                    )

                return (
                    f"Booking {result['pnr']} "
                    f"has been cancelled successfully."
                )

            return (
                f"Sorry, I could not find a booking "
                f"with PNR {pnr}."
            )

        return (
            "A PNR must contain exactly 6 characters. "
            "Please enter your valid PNR."
        )


    # =====================================================
    # NEW CANCELLATION REQUEST
    # =====================================================

    if "cancel" in message_lower:

        pnr = extract_pnr(message)

        if pnr:

            result = cancel_booking(pnr)

            if result:

                if result["status"] == "Already Cancelled":

                    return (
                        f"Booking {result['pnr']} "
                        f"is already cancelled."
                    )

                return (
                    f"Booking {result['pnr']} "
                    f"has been cancelled successfully."
                )

            return (
                f"Sorry, I could not find a booking "
                f"with PNR {pnr}."
            )

        cancel_state["waiting_for_pnr"] = True

        return (
            "Please provide your 6-character PNR "
            "to cancel the booking."
        )


    # =====================================================
    # WEBSITE BOOKING
    # =====================================================
    #
    # IMPORTANT:
    #
    # This MUST come before the normal
    # "book flight" intent.
    #
    # Example:
    #
    # I want to book flight BZ154
    # from Hyderabad to Mumbai
    #
    # The old code reset the step to "origin".
    #
    # This code directly selects the flight.
    # =====================================================

    if (
        "book flight" in message_lower
        or "book this flight" in message_lower
        or "i want to book" in message_lower
    ):

        website_booking_result = (
            initialize_booking_from_website(
                message
            )
        )

        if website_booking_result is not None:

            return website_booking_result


    # =====================================================
    # BOOKING CONVERSATION
    # =====================================================


    # -----------------------------------------------------
    # STEP 1 - ORIGIN
    # -----------------------------------------------------

    if booking_state.get("step") == "origin":

        origin_code = get_airport_code(message.strip())

        if not origin_code:

            return (
                f"I could not recognize '{message}' as a city or airport.\n\n"
                "Please enter a valid city or airport.\n"
                "Examples: Hyderabad, Mumbai, Delhi, Chennai, Bengaluru, "
                "Amritsar, Chandigarh, Goa."
            )

        booking_state["origin"] = message.strip()
        booking_state["step"] = "destination"

        return "Great! Where are you travelling to?"


    # -----------------------------------------------------
    # STEP 2 - DESTINATION
    # -----------------------------------------------------

    
    if booking_state.get("step") == "destination":

        destination_code = get_airport_code(message.strip())

        if not destination_code:
            return (
                f"I could not recognize '{message}' as a city or airport.\n\n"
                "Please enter a valid city or airport.\n"
                "Examples: Hyderabad, Mumbai, Delhi, Chennai, Bengaluru, "
                "Amritsar, Chandigarh, Goa."
            )

        booking_state["destination"] = message.strip()

        origin = booking_state["origin"]
        destination = booking_state["destination"]

        if booking_state.get("origin_code") == destination_code:
            return (
                "Source and destination cannot be the same airport. "
                "Please enter a different destination."
            )

        external_flights = search_external_flights(
            origin,
            destination
        )

        if isinstance(external_flights, dict) and external_flights.get("error"):
            return (
                f"I couldn't search flights from {origin} to {destination}. "
                f"{external_flights['error']}\n"
                "Please try another city or airport."
            )

        if isinstance(external_flights, list) and external_flights:

            booking_state["flights"] = external_flights
            booking_state["step"] = "flight"

            response = (
                f"Flights found from {origin} to {destination}:\n\n"
            )

            for index, flight in enumerate(external_flights[:5], start=1):
                response += (
                    f"{index}. "
                    f"{flight['flight_number']} - "
                    f"{flight['airline']} - "
                    f"Departure: {flight['departure_time']} - "
                    f"Arrival: {flight['arrival_time']}\n"
                )

            response += (
                "\nPlease enter the flight number you want to book."
            )

            return response

        flight = search_flight(origin, destination)

        if isinstance(flight, dict) and flight.get("error"):
            return (
                f"No flights could be retrieved from {origin} to {destination}. "
                "Please try again with another city or airport."
            )

        if flight:

            booking_state["flights"] = [flight]
            booking_state["step"] = "flight"

            return (
                f"Flight {flight['flight_number']} is available "
                f"from {origin} to {destination}. "
                "Please enter the passenger name."
            )

        return (
            f"Sorry, no flights were found from {origin} to {destination}. "
            "Please try another route."
        )



        # -------------------------------------------------
        # REAL FLIGHTS FOUND
        # -------------------------------------------------

        if external_flights:

            booking_state["flights"] = (
                external_flights
            )

            booking_state["step"] = "flight"

            response = (
                f"Flights found from "
                f"{origin} to {destination}:\n\n"
            )

            for index, flight in enumerate(
                external_flights[:5],
                start=1
            ):

                response += (
                    f"{index}. "
                    f"{flight['flight_number']} - "
                    f"{flight['airline']} - "
                    f"Departure: "
                    f"{flight['departure_time']} - "
                    f"Arrival: "
                    f"{flight['arrival_time']}\n"
                )

            response += (
                "\nPlease enter the flight number "
                "you want to book."
            )

            return response


        # -------------------------------------------------
        # FALLBACK TO SQLITE
        # -------------------------------------------------

        flight = search_flight(
            origin,
            destination
        )

        if flight:

            booking_state["flights"] = [
                flight
            ]

            booking_state["step"] = "flight"

            return (
                f"Flight "
                f"{flight['flight_number']} "
                f"is available from "
                f"{flight['origin']} to "
                f"{flight['destination']}.\n"
                f"Departure: "
                f"{flight['departure_time']}\n"
                f"Arrival: "
                f"{flight['arrival_time']}\n\n"
                f"Please enter the flight number "
                f"you want to book."
            )


        return (
            f"Sorry, I could not find flights "
            f"from {origin} to {destination}."
        )


    # =====================================================
    # STEP 3 - SELECT FLIGHT
    # =====================================================

    if booking_state.get("step") == "flight":

        selected_flight_number = (
            message.strip().upper()
        )

        selected_flight = None


        for flight in booking_state.get(
            "flights",
            []
        ):

            current_number = (
                flight.get("flight_number") or ""
            ).upper()

            if current_number == selected_flight_number:

                selected_flight = flight

                break


        if selected_flight is None:

            return (
                "I could not find that flight "
                "in the available flights. "
                "Please enter a valid flight number."
            )


        booking_state["selected_flight"] = (
            selected_flight
        )

        booking_state["step"] = "name"


        return (
            f"Great! You selected "
            f"{selected_flight['flight_number']} "
            f"from "
            f"{selected_flight['origin']} "
            f"to "
            f"{selected_flight['destination']}.\n\n"
            f"Please enter the passenger name."
        )


    # =====================================================
    # STEP 4 - PASSENGER NAME
    # =====================================================

    if booking_state.get("step") == "name":

        booking_state["name"] = message

        booking_state["step"] = "email"

        return (
            f"Thanks, "
            f"{booking_state['name']}!\n\n"
            f"What is the passenger email address?"
        )


    # =====================================================
    # STEP 5 - EMAIL
    # =====================================================

    if booking_state.get("step") == "email":

        booking_state["email"] = message

        booking_state["step"] = "phone"

        return (
            "Thanks! What is the passenger "
            "phone number?"
        )


    # =====================================================
    # STEP 6 - PHONE
    # =====================================================

    if booking_state.get("step") == "phone":

        booking_state["phone"] = message

        selected_flight = (
            booking_state.get(
                "selected_flight"
            )
        )


        # Check selected flight

        if selected_flight is None:

            return (
                "Sorry, I could not find "
                "the selected flight."
            )


        # -------------------------------------------------
        # FIND OR CREATE FLIGHT IN SQLITE
        # -------------------------------------------------

        local_flight = get_or_create_flight(
            selected_flight
        )


        if local_flight is None:

            return (
                "Sorry, I could not save "
                "the selected flight."
            )


        booking_state["flight_id"] = (
            local_flight["flight_id"]
        )


        # -------------------------------------------------
        # CREATE PENDING BOOKING
        # -------------------------------------------------

        pending_booking = create_pending_booking(
            booking_state["name"],
            booking_state["email"],
            booking_state["phone"],
            booking_state["flight_id"]
        )


        if pending_booking is None:

            return (
                "Sorry, I could not create "
                "the pending booking."
            )


        booking_state["booking_id"] = (
            pending_booking["booking_id"]
        )


        booking_state["step"] = "payment"


        return (
            "Passenger details saved successfully.\n\n"
            f"Booking ID: "
            f"{pending_booking['booking_id']}\n"
            "Booking Status: Pending Payment\n\n"
            "Please enter the payment amount.\n"
            "For example: Pay 5000"
        )


    # =====================================================
    # STEP 7 - PAYMENT
    # =====================================================

    if booking_state.get("step") == "payment":

        amount_match = re.search(
            r"\d+",
            message
        )


        if not amount_match:

            return (
                "Please enter a valid payment amount.\n"
                "For example: Pay 5000"
            )


        amount = int(
            amount_match.group()
        )


        # -------------------------------------------------
        # PROCESS TEST PAYMENT
        # -------------------------------------------------

        result = make_payment(amount)


        if result["status"] != "success":

            return (
                f"Payment failed: "
                f"{result['message']}"
            )


        # Store payment information

        booking_state["payment_id"] = (
            result["payment_id"]
        )

        booking_state["payment_amount"] = (
            result["amount"]
        )


        # -------------------------------------------------
        # CREATE FINAL BOOKING
        # -------------------------------------------------

        booking = create_booking(
            booking_state["name"],
            booking_state["email"],
            booking_state["phone"],
            booking_state["flight_id"]
        )


        if booking is None:

            return (
                "Payment was successful, "
                "but I could not create the booking."
            )


        # -------------------------------------------------
        # BOOKING COMPLETED
        # -------------------------------------------------

        booking_state["step"] = "completed"


        # Send completed booking to n8n

        send_booking_completed_to_n8n(
            booking,
            result
        )


        return (
            "Payment successful! 💳\n\n"
            f"Payment ID: "
            f"{result['payment_id']}\n"
            f"Amount: ₹{result['amount']}\n\n"
            "Booking created successfully! 🎫\n\n"
            f"PNR: {booking['pnr']}\n"
            f"Booking ID: {booking['booking_id']}\n"
            f"Passenger: {booking['name']}\n"
            f"Email: {booking['email']}\n"
            f"Phone: {booking['phone']}\n"
            f"Flight: {booking['flight_number']}\n"
            f"From: {booking['origin']}\n"
            f"To: {booking['destination']}\n"
            f"Status: {booking['booking_status']}"
        )


    # =====================================================
    # REFUND CHECK TOOL
    # =====================================================

    if "refund" in message_lower:

        pnr = extract_pnr(message)


        if pnr:

            result = check_refund(pnr)


            if result:

                return (
                    f"PNR: {result['pnr']}\n"
                    f"Booking Status: "
                    f"{result['booking_status']}\n"
                    f"Refund Amount: "
                    f"₹{result['refund_amount']}"
                )


            return (
                f"Sorry, I could not find a booking "
                f"with PNR {pnr}."
            )


        return (
            "Please provide your 6-character PNR "
            "to check the refund."
        )


    # =====================================================
    # STANDALONE TEST PAYMENT
    # =====================================================

    if (
        "pay" in message_lower
        or "payment" in message_lower
    ):

        amount_match = re.search(
            r"\d+",
            message
        )


        if amount_match:

            amount = int(
                amount_match.group()
            )

            result = make_payment(amount)


            if result["status"] == "success":

                return (
                    "Payment successful! 💳\n\n"
                    f"Payment ID: "
                    f"{result['payment_id']}\n"
                    f"Amount: ₹{result['amount']}\n"
                    f"Status: {result['status']}"
                )


            return (
                f"Payment failed: "
                f"{result['message']}"
            )


        return (
            "Please provide the payment amount. "
            "For example: Pay 5000"
        )


    # =====================================================
    # NORMAL BOOKING REQUEST
    # =====================================================

    if (
        "book a flight" in message_lower
        or "book flight" in message_lower
        or "make a booking" in message_lower
        or "create booking" in message_lower
        or "i want to book" in message_lower
    ):

        booking_state.clear()

        booking_state["step"] = "origin"

        return (
            "Sure! I can help you book a flight. "
            "Where are you travelling from?"
        )


    # =====================================================
    # BOOKING LOOKUP
    # =====================================================

    if (
        "booking" in message_lower
        or "pnr" in message_lower
    ):

        pnr = extract_pnr(message)


        if pnr:

            booking = check_booking(pnr)


            if booking:

                return (
                    f"Booking {booking['pnr']} "
                    f"is "
                    f"{booking['booking_status']}. "
                    f"Passenger: "
                    f"{booking['name']}. "
                    f"Flight: "
                    f"{booking['flight_number']} "
                    f"from "
                    f"{booking['origin']} "
                    f"to "
                    f"{booking['destination']}."
                )


            return (
                f"Sorry, I could not find a booking "
                f"with PNR {pnr}."
            )


        return (
            "Please provide your 6-character PNR "
            "to check the booking."
        )


    # =====================================================
    # FLIGHT SEARCH TOOL
    # =====================================================

    if "flight" in message_lower:

        route_match = re.search(
            r"from\s+([A-Za-z ]+?)"
            r"\s+to\s+([A-Za-z ]+)",
            message,
            re.IGNORECASE
        )


        if route_match:

            origin = (
                route_match.group(1)
                .strip()
            )

            destination = (
                route_match.group(2)
                .strip()
            )


            # -------------------------------------------------
            # SEARCH EXTERNAL API
            # -------------------------------------------------

            external_flights = (
                search_external_flights(
                    origin,
                    destination
                )
            )


            if external_flights:

                flight = external_flights[0]


                return (
                    f"Flight "
                    f"{flight['flight_number']} "
                    f"is available from "
                    f"{flight['origin']} to "
                    f"{flight['destination']}. "
                    f"Departure: "
                    f"{flight['departure_time']}. "
                    f"Arrival: "
                    f"{flight['arrival_time']}."
                )


            # -------------------------------------------------
            # FALLBACK SQLITE
            # -------------------------------------------------

            flight = search_flight(
                origin,
                destination
            )


            if flight:

                return (
                    f"Flight "
                    f"{flight['flight_number']} "
                    f"is available from "
                    f"{flight['origin']} to "
                    f"{flight['destination']}. "
                    f"Departure: "
                    f"{flight['departure_time']}. "
                    f"Arrival: "
                    f"{flight['arrival_time']}."
                )


            return (
                f"Sorry, I could not find a flight "
                f"from {origin} to {destination}."
            )


        return (
            "Please provide the route, for example: "
            "Find flights from Hyderabad to Delhi."
        )


    # =====================================================
    # KNOWLEDGE BASE / RAG
    # =====================================================

    if (
        "baggage" in message_lower
        or "luggage" in message_lower
        or "check-in" in message_lower
        or "check in" in message_lower
        or "documents" in message_lower
        or "travel documents" in message_lower
        or "cancellation policy" in message_lower
        or "refund policy" in message_lower
        or "airport" in message_lower
    ):

        return search_knowledge(message)


    # =====================================================
    # UNKNOWN REQUEST
    # =====================================================

    return (
        "I'm not sure how to handle that request yet."
    )


# =========================================================
# RUN AGENT DIRECTLY
# =========================================================

if __name__ == "__main__":

    print("AI Agent started.")

    print("Type 'exit' to stop the Agent.")


    while True:

        message = input(
            "\nEnter your request: "
        )


        if message.lower() == "exit":

            print("AI Agent stopped.")

            break


        response = run_agent(message)


        print("\nAgent response:")

        print(response)