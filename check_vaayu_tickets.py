from pathlib import Path
import re
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "airline.db"

print("Checking database:", DB_PATH)
if not DB_PATH.exists():
    print("ERROR: airline.db was not found beside this script.")
    raise SystemExit(1)

email = input("Enter the same booking email used on My Tickets: ").strip()
phone = input("Enter the same booking phone number used on My Tickets: ").strip()

def digits(value):
    return re.sub(r"\D", "", str(value or ""))

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
try:
    rows = conn.execute(
        """
        SELECT b.booking_id, b.pnr, b.booking_status,
               c.email, c.phone, f.flight_number
        FROM bookings b
        JOIN customers c ON b.customer_id = c.customer_id
        LEFT JOIN flights f ON b.flight_id = f.flight_id
        WHERE LOWER(TRIM(c.email)) = LOWER(TRIM(?))
        ORDER BY b.booking_id DESC
        """,
        (email,),
    ).fetchall()

    print("\nBookings found for that email:", len(rows))
    if not rows:
        print("RESULT: No customer/booking matched this email in this airline.db.")
        print("Check that this is the same database file used by the running Flask app,")
        print("and that the email entered is the one saved during booking.")
    else:
        exact_phone = 0
        normalized_phone = 0
        eligible = 0
        for row in rows:
            stored = str(row["phone"] or "")
            exact = stored.strip() == phone
            normalized = digits(stored) == digits(phone)
            has_pnr = bool(str(row["pnr"] or "").strip())
            status = str(row["booking_status"] or "").strip()
            status_ok = status.casefold() in {"confirmed", "cancelled"}
            exact_phone += int(exact)
            normalized_phone += int(normalized)
            eligible += int(normalized and has_pnr and status_ok)
            print(
                f"booking_id={row['booking_id']} | flight={row['flight_number'] or 'N/A'}"
                f" | status={status or 'EMPTY'} | PNR={'YES' if has_pnr else 'NO'}"
                f" | phone_exact={'YES' if exact else 'NO'}"
                f" | phone_digits_match={'YES' if normalized else 'NO'}"
            )
        print("\nExact phone matches:", exact_phone)
        print("Phone matches after removing spaces/+/-:", normalized_phone)
        print("Rows eligible for My Tickets when phone is normalized:", eligible)
        if normalized_phone and not exact_phone:
            print("LIKELY FIX: backend phone comparison is too strict; compare digits only.")
        elif normalized_phone and not eligible:
            print("LIKELY FIX: booking status or PNR is preventing the ticket from appearing.")
        elif not normalized_phone:
            print("LIKELY FIX: entered phone does not match the phone saved with this email.")
finally:
    conn.close()
