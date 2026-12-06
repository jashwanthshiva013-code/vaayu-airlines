import sqlite3

connection = sqlite3.connect("airline.db")

cursor = connection.cursor()


# Check whether bookings table exists
cursor.execute("""
CREATE TABLE IF NOT EXISTS bookings (
    booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    flight_id INTEGER NOT NULL,
    booking_status TEXT NOT NULL
)
""")

# --------------------------------
# PAYMENTS TABLE
# --------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS payments (

    payment_id TEXT PRIMARY KEY,

    booking_id INTEGER,

    amount REAL NOT NULL,

    status TEXT NOT NULL,

    FOREIGN KEY (booking_id)
        REFERENCES bookings(booking_id)

)
""")

# Check existing columns in bookings table
cursor.execute("PRAGMA table_info(bookings)")

columns = cursor.fetchall()

column_names = [column[1] for column in columns]


# Add PNR column if it does not exist
if "pnr" not in column_names:
    cursor.execute("""
    ALTER TABLE bookings
    ADD COLUMN pnr TEXT
    """)


# Add booking_date column if it does not exist
if "booking_date" not in column_names:
    cursor.execute("""
    ALTER TABLE bookings
    ADD COLUMN booking_date TEXT
    """)


# Create customers table
cursor.execute("""
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT
)
""")


# Create flights table
cursor.execute("""
CREATE TABLE IF NOT EXISTS flights (
    flight_id INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_number TEXT NOT NULL,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    departure_time TEXT NOT NULL,
    arrival_time TEXT NOT NULL
)
""")


# Add sample customer Rahul if not already present
cursor.execute(
    "SELECT * FROM customers WHERE email = ?",
    ("rahul@gmail.com",)
)

if not cursor.fetchone():
    cursor.execute("""
    INSERT INTO customers
    (name, email, phone)
    VALUES (?, ?, ?)
    """, ("Rahul", "rahul@gmail.com", "9876543210"))


# Add sample customer Priya if not already present
cursor.execute(
    "SELECT * FROM customers WHERE email = ?",
    ("priya@gmail.com",)
)

if not cursor.fetchone():
    cursor.execute("""
    INSERT INTO customers
    (name, email, phone)
    VALUES (?, ?, ?)
    """, ("Priya", "priya@gmail.com", "9876543211"))


# Add sample flight AI101 if not already present
cursor.execute(
    "SELECT * FROM flights WHERE flight_number = ?",
    ("AI101",)
)

if not cursor.fetchone():
    cursor.execute("""
    INSERT INTO flights
    (flight_number, origin, destination, departure_time, arrival_time)
    VALUES (?, ?, ?, ?, ?)
    """, (
        "AI101",
        "Hyderabad",
        "Delhi",
        "10:00",
        "12:15"
    ))


# Add sample booking if not already present
cursor.execute("""
SELECT * FROM bookings
WHERE customer_id = ? AND flight_id = ?
""", (1, 1))

if not cursor.fetchone():
    cursor.execute("""
    INSERT INTO bookings
    (customer_id, flight_id, booking_status)
    VALUES (?, ?, ?)
    """, (1, 1, "Confirmed"))


# Save changes
connection.commit()

print("Database setup completed successfully!")


# Show bookings table
cursor.execute("SELECT * FROM bookings")

bookings = cursor.fetchall()

print("Bookings:")
print(bookings)

# --------------------------------
# FLIGHT STATUS MONITORING TABLE
# --------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS flight_status_monitor (
    monitor_id INTEGER PRIMARY KEY AUTOINCREMENT,

    booking_id INTEGER NOT NULL,

    flight_number TEXT NOT NULL,

    previous_status TEXT NOT NULL DEFAULT 'Scheduled',

    current_status TEXT,

    last_notified TEXT,

    notification_status TEXT DEFAULT 'Not Sent',

    FOREIGN KEY (booking_id)
        REFERENCES bookings(booking_id)
)
""")

connection.close()