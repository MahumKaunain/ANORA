"""Creates community.db and loads the community helpers.

Helpers come from community_seed.json (your real demo data, kept OUT of git).
If that file does not exist, community_seed.example.json (dummy data) is used.

Run:  python database_setup.py
"""
import json
import os
import sqlite3

DB_FILE = "community.db"
SEED_FILE = "community_seed.json"
EXAMPLE_SEED_FILE = "community_seed.example.json"

COLUMNS = {
    "email": "TEXT",
    "phone": "TEXT",
    "area": "TEXT",
}


def create_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS community_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            area TEXT
        )
    """)
    # Upgrade older databases that are missing a column
    existing = {row[1] for row in conn.execute("PRAGMA table_info(community_members)")}
    for col, col_type in COLUMNS.items():
        if col not in existing:
            conn.execute(f"ALTER TABLE community_members ADD COLUMN {col} {col_type}")


def load_seed():
    path = SEED_FILE if os.path.exists(SEED_FILE) else EXAMPLE_SEED_FILE
    with open(path, "r", encoding="utf-8") as f:
        helpers = json.load(f)
    print(f"📄 Loading helpers from {path}")
    return helpers


def init_db():
    helpers = load_seed()
    conn = sqlite3.connect(DB_FILE)
    try:
        create_table(conn)
        conn.execute("DELETE FROM community_members")   # fresh start, no duplicates
        conn.executemany(
            """INSERT INTO community_members (name, email, phone, latitude, longitude, area)
               VALUES (:name, :email, :phone, :latitude, :longitude, :area)""",
            [{"email": None, "phone": None, "area": None, **h} for h in helpers],
        )
        conn.commit()
    finally:
        conn.close()
    print(f"✅ community.db ready with {len(helpers)} helpers")


if __name__ == "__main__":
    init_db()
