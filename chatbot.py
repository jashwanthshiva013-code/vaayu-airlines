
import re
from mongodb_connection import connect_mongodb

db = connect_mongodb()


def search_flights(origin, destination):

    flights = list(db.flights.find({
        "origin": {"$regex": f"^{re.escape(origin)}$", "$options": "i"},
        "destination": {"$regex": f"^{re.escape(destination)}$", "$options": "i"}
    }))

    if not flights:
        return "Sorry, no flights are available for this route."

    response = "\nAvailable Flights:\n"

    for flight in flights:
        response += (
            f"\nFlight Number: {flight['flight_number']}"
            f"\nAirline: {flight['airline']}"
            f"\nFrom: {flight['origin']}"
            f"\nTo: {flight['destination']}"
            f"\nDeparture: {flight['departure']}"
            f"\nArrival: {flight['arrival']}"
            f"\nPrice: Rs. {flight['price']}"
            f"\nSeats Available: {flight['seats_available']}\n"
        )

    return response


def chatbot():

    print("\n================================")
    print("       AIRLINE AI ASSISTANT")
    print("================================")
    print("Welcome! How can I help you?")
    print("Type 'exit' to close the chatbot.")

    while True:

        user_input = input("\nYou: ").strip()
        message = user_input.lower()

        if message in ["exit", "quit", "bye"]:
            print("Bot: Thank you for using Airline AI Assistant!")
            break

        elif message in ["hi", "hello", "hey", "hye", "hii", "hai"]:
            print("Bot: Hello! Welcome to Airline AI Assistant.")

        elif "flight" in message and "from" in message and "to" in message:

            match = re.search(
                r"from\s+(.+?)\s+to\s+(.+)",
                message
            )

            if match:

                origin = match.group(1).strip()
                destination = match.group(2).strip()

                if db is not None:
                    print("Bot:", search_flights(origin, destination))
                else:
                    print("Bot: Database connection unavailable.")

            else:
                print("Bot: Please provide departure and destination cities.")

        elif "flight" in message:

            print("Bot: Please enter your route like this:")
            print("Find flights from Hyderabad to Delhi")

        elif "book" in message:

            print("Bot: You can book flights using our booking_system.py.")

        elif "service" in message or "help" in message:

            print("""
Bot: I can help you with:

1. Search available flights
2. Check flight prices
3. Check available seats
4. Understand the booking process
5. Find flight information
""")

        elif "thank" in message:

            print("Bot: You're welcome! Have a great journey.")

        else:

            print("Bot: Sorry, I didn't understand. Please try again.")


if __name__ == "__main__":

    if db is not None:
        chatbot()
    else:
        print("Unable to start chatbot. Check database connection.")
