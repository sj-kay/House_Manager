"""
One-time migration: copies all data from local inventory.db (SQLite)
into Supabase (PostgreSQL).  Safe to re-run — clears destination tables first.
"""
import sqlite3
import psycopg2
import tomllib
from pathlib import Path

SQLITE_FILE = Path(__file__).parent / "inventory.db"
secrets = tomllib.loads((Path(__file__).parent / ".streamlit" / "secrets.toml").read_text())
PG_URL = secrets["database_url"]


def migrate():
    sqlite = sqlite3.connect(SQLITE_FILE)
    pg = psycopg2.connect(PG_URL)
    pg_cur = pg.cursor()

    # ── Create tables if they don't exist yet ────────────────────────
    pg_cur.execute("""
        CREATE TABLE IF NOT EXISTS inventory_items (
            id SERIAL PRIMARY KEY, name TEXT NOT NULL,
            location TEXT NOT NULL, quantity INTEGER NOT NULL,
            minimum_quantity INTEGER NOT NULL
        )
    """)
    pg_cur.execute("""
        CREATE TABLE IF NOT EXISTS grocery_items (
            id SERIAL PRIMARY KEY, name TEXT NOT NULL,
            quantity INTEGER NOT NULL, location TEXT NOT NULL DEFAULT 'Other',
            inventory_item_id INTEGER, purchased INTEGER NOT NULL DEFAULT 0
        )
    """)
    pg_cur.execute("""
        CREATE TABLE IF NOT EXISTS calendar_events (
            id SERIAL PRIMARY KEY, title TEXT NOT NULL,
            event_date TEXT NOT NULL, notes TEXT, google_event_id TEXT
        )
    """)

    # ── Clear destination tables ─────────────────────────────────────
    pg_cur.execute("TRUNCATE inventory_items, grocery_items, calendar_events RESTART IDENTITY CASCADE")
    print("Cleared destination tables.")

    # ── Inventory items ──────────────────────────────────────────────
    rows = sqlite.execute(
        "SELECT id, name, location, quantity, minimum_quantity FROM inventory_items ORDER BY id"
    ).fetchall()
    for row in rows:
        pg_cur.execute(
            "INSERT INTO inventory_items (id, name, location, quantity, minimum_quantity) VALUES (%s,%s,%s,%s,%s)",
            row,
        )
    # Reset sequence to max id
    if rows:
        pg_cur.execute("SELECT setval('inventory_items_id_seq', (SELECT MAX(id) FROM inventory_items))")
    print(f"Migrated {len(rows)} inventory items.")

    # ── Grocery items ────────────────────────────────────────────────
    rows = sqlite.execute(
        "SELECT id, name, quantity, location, inventory_item_id, purchased FROM grocery_items ORDER BY id"
    ).fetchall()
    for row in rows:
        pg_cur.execute(
            "INSERT INTO grocery_items (id, name, quantity, location, inventory_item_id, purchased) VALUES (%s,%s,%s,%s,%s,%s)",
            row,
        )
    if rows:
        pg_cur.execute("SELECT setval('grocery_items_id_seq', (SELECT MAX(id) FROM grocery_items))")
    print(f"Migrated {len(rows)} grocery items.")

    # ── Calendar events ──────────────────────────────────────────────
    # Handle both old schema (without google_event_id) and new schema
    try:
        rows = sqlite.execute(
            "SELECT id, title, event_date, notes, google_event_id FROM calendar_events ORDER BY id"
        ).fetchall()
    except Exception:
        rows = sqlite.execute(
            "SELECT id, title, event_date, notes FROM calendar_events ORDER BY id"
        ).fetchall()
        rows = [(r[0], r[1], r[2], r[3], None) for r in rows]
    for row in rows:
        pg_cur.execute(
            "INSERT INTO calendar_events (id, title, event_date, notes, google_event_id) VALUES (%s,%s,%s,%s,%s)",
            row,
        )
    if rows:
        pg_cur.execute("SELECT setval('calendar_events_id_seq', (SELECT MAX(id) FROM calendar_events))")
    print(f"Migrated {len(rows)} calendar events.")

    pg.commit()
    pg.close()
    sqlite.close()
    print("\nMigration complete!")


if __name__ == "__main__":
    migrate()
