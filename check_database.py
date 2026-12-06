import sqlite3
import os

db_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "airline.db"
)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

tables = cursor.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
).fetchall()

print("DATABASE:", db_path)
print("\nDATABASE TABLES:")

for table in tables:
    name = table[0]
    print("\nTABLE:", name)

    columns = cursor.execute(
        f'PRAGMA table_info("{name}")'
    ).fetchall()

    for column in columns:
        print(column)

conn.close()