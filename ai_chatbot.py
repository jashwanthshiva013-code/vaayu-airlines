
import os
from dotenv import load_dotenv
from google import genai
from mongodb_connection import connect_mongodb

load_dotenv()

db = connect_mongodb()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

def get_flight_data():

    if db is None:
        return "Flight database is unavailable."

    flights = list(db.flights.find({}, {"_id": 0}))

    return str(flights)


def chatbot():

    print("\n================================")
    print("     AIRLINE GENERATIVE AI")
    print("================================")
    print("Ask me anything about flights!")
    print("Type 'exit' to close.")

    flight_data = get_flight_data()

    while True:

        user_input = input("\nYou: ").strip()

        if user_input.lower() in ["exit", "quit", "bye"]:
            print("Bot: Thank you for using Airline AI Assistant!")
            break

        prompt = f"""
        You are a helpful Airline AI Assistant.

        Available flight information:
        {flight_data}

        Answer passenger questions clearly and politely.

        Only provide flight details that exist in the supplied data.
        Do not invent flight numbers, prices, or seat availability.

        Passenger question: {user_input}
        """

        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )

            print("\nBot:", response.text)

        except Exception as e:
            print("AI Error:", e)


if __name__ == "__main__":
    if db is not None:
        chatbot()
    else:
        print("Database connection failed!")
