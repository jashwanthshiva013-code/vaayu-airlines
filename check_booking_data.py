
import sqlite3

conn = sqlite3.connect("airline.db")
cursor = conn.cursor()

print("===== RECORD COUNTS =====")

for table in ["customers", "flights", "bookings", "payments"]:
    count = cursor.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"{table}: {count}")

print("\n===== BOOKINGS WITH MISSING PNR =====")

rows = cursor.execute("""
    SELECT booking_id, customer_id, flight_id, booking_status
    FROM bookings
    WHERE pnr IS NULL OR pnr = ''
""").fetchall()

for row in rows:
    print(row)

print("\n===== BOOKINGS WITH INVALID CUSTOMER =====")

rows = cursor.execute("""
    SELECT b.booking_id, b.customer_id
    FROM bookings b
    LEFT JOIN customers c
        ON b.customer_id = c.customer_id
    WHERE c.customer_id IS NULL
""").fetchall()

for row in rows:
    print(row)

print("\n===== BOOKINGS WITH INVALID FLIGHT =====")

rows = cursor.execute("""
    SELECT b.booking_id, b.flight_id
    FROM bookings b
    LEFT JOIN flights f
        ON b.flight_id = f.flight_id
    WHERE f.flight_id IS NULL
""").fetchall()

for row in rows:
    print(row)

conn.close()
