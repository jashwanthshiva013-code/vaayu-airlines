
from mongodb_connection import connect_mongodb

db = connect_mongodb()

if db is not None:
    print("Database Name:", db.name)
    print("Connection Test Passed!")
else:
    print("Database Connection Failed!")
