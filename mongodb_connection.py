
import os
from pymongo import MongoClient
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()

username = quote_plus(os.getenv("MONGO_USERNAME"))
password = quote_plus(os.getenv("MONGO_PASSWORD"))

MONGO_URI = (
    f"mongodb+srv://{username}:{password}"
    "@cluster0.2lor5ub.mongodb.net/"
    "?retryWrites=true&w=majority"
)

client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=10000
)

db = client["airline_ai_assistant"]

def connect_mongodb():
    try:
        client.admin.command("ping")
        print("MongoDB Connected Successfully!")
        return db
    except Exception as e:
        print("MongoDB Connection Failed:", e)
        return None
