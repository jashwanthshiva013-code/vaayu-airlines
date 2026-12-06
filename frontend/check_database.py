import sqlite3

conn = sqlite3.connect("airline.db")
cursor = conn.cursor()

tables = cursor.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
).fetchall()

print("DATABASE TABLES:")

for table in tables:
    name = table[0]
    print("\nTABLE:", name)

    columns = cursor.execute(
        f'PRAGMA table_info("{name}")'
    ).fetchall()

    for column in columns:
        print(column)

conn.close()