
from mongodb_connection import connect_mongodb

db = connect_mongodb()

if db is not None:

    collections = ["users", "flights", "bookings"]

    existing_collections = db.list_collection_names()

    for collection in collections:
        if collection not in existing_collections:
            db.create_collection(collection)
            print(f"{collection} collection created successfully!")
        else:
            print(f"{collection} collection already exists!")

    print("\nDatabase setup completed successfully!")

