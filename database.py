import psycopg2
from contextlib import contextmanager
from pathlib import Path


def _get_database_url():
    try:
        import streamlit as st
        return st.secrets["database_url"]
    except Exception:
        import tomllib
        secrets_path = Path(__file__).parent / ".streamlit" / "secrets.toml"
        return tomllib.loads(secrets_path.read_text())["database_url"]


@contextmanager
def _get_connection():
    conn = psycopg2.connect(_get_database_url())
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_tables():
    with _get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS inventory_items (
                id               SERIAL PRIMARY KEY,
                name             TEXT NOT NULL,
                location         TEXT NOT NULL,
                quantity         INTEGER NOT NULL,
                minimum_quantity INTEGER NOT NULL,
                auto_grocery     BOOLEAN NOT NULL DEFAULT TRUE
            )
        """)

        # Migration: add auto_grocery if missing, default freezer items to false
        cur.execute("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='inventory_items' AND column_name='auto_grocery'
                ) THEN
                    ALTER TABLE inventory_items ADD COLUMN auto_grocery BOOLEAN NOT NULL DEFAULT TRUE;
                    UPDATE inventory_items SET auto_grocery = FALSE WHERE location = 'Freezer';
                END IF;
            END $$;
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS grocery_items (
                id                SERIAL PRIMARY KEY,
                name              TEXT NOT NULL,
                quantity          INTEGER NOT NULL,
                location          TEXT NOT NULL DEFAULT 'Other',
                inventory_item_id INTEGER,
                purchased         INTEGER NOT NULL DEFAULT 0
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS calendar_events (
                id              SERIAL PRIMARY KEY,
                title           TEXT NOT NULL,
                event_date      TEXT NOT NULL,
                notes           TEXT,
                google_event_id TEXT
            )
        """)


# ─── Inventory functions ──────────────────────────────────────────────────────

def find_inventory_item(name, location):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, name, location, quantity, minimum_quantity
            FROM inventory_items
            WHERE LOWER(TRIM(name)) = LOWER(TRIM(%s))
              AND LOWER(TRIM(location)) = LOWER(TRIM(%s))
            """,
            (name, location),
        )
        return cur.fetchone()


def add_inventory_item(name, location, quantity, minimum_quantity, auto_grocery=None):
    name = name.strip().title()
    if auto_grocery is None:
        auto_grocery = location != "Freezer"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, quantity FROM inventory_items
            WHERE LOWER(name) = LOWER(%s) AND LOWER(location) = LOWER(%s)
            """,
            (name, location),
        )
        existing = cur.fetchone()
        if existing:
            cur.execute(
                "UPDATE inventory_items SET quantity = %s WHERE id = %s",
                (existing[1] + quantity, existing[0]),
            )
        else:
            cur.execute(
                """
                INSERT INTO inventory_items (name, location, quantity, minimum_quantity, auto_grocery)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (name, location, quantity, minimum_quantity, auto_grocery),
            )


def get_inventory_items():
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, name, location, quantity, minimum_quantity, auto_grocery
            FROM inventory_items
            ORDER BY location, name
            """
        )
        return cur.fetchall()


def update_inventory_quantity(item_id, quantity):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE inventory_items SET quantity = %s WHERE id = %s",
            (quantity, item_id),
        )


def add_inventory_quantity(item_id, quantity_to_add):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE inventory_items SET quantity = quantity + %s WHERE id = %s",
            (quantity_to_add, item_id),
        )


def update_inventory_item(item_id, edited_name, edited_location, edited_minimum_quantity, auto_grocery):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE inventory_items
            SET name = %s, location = %s, minimum_quantity = %s, auto_grocery = %s
            WHERE id = %s
            """,
            (edited_name, edited_location, edited_minimum_quantity, auto_grocery, item_id),
        )


def delete_inventory_item(item_id):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM inventory_items WHERE id = %s", (item_id,))


# ─── Grocery functions ────────────────────────────────────────────────────────

def get_grocery_items():
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, name, quantity, location, inventory_item_id, purchased
            FROM grocery_items
            ORDER BY location, purchased, name
            """
        )
        return cur.fetchall()


def add_grocery_item(name, quantity, location, inventory_item_id=None):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO grocery_items (name, quantity, location, inventory_item_id)
            VALUES (%s, %s, %s, %s)
            """,
            (name, quantity, location, inventory_item_id),
        )


def sync_low_stock_to_grocery():
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT i.id, i.name, i.quantity, i.minimum_quantity, i.location
            FROM inventory_items i
            WHERE i.quantity <= i.minimum_quantity
            AND i.auto_grocery = TRUE
            AND i.id NOT IN (
                SELECT inventory_item_id FROM grocery_items
                WHERE inventory_item_id IS NOT NULL AND purchased = 0
            )
            """
        )
        low_items = cur.fetchall()
        for item_id, name, quantity, minimum_quantity, location in low_items:
            needed = max(1, minimum_quantity - quantity)
            cur.execute(
                """
                INSERT INTO grocery_items (name, quantity, location, inventory_item_id)
                VALUES (%s, %s, %s, %s)
                """,
                (name, needed, location, item_id),
            )
        return len(low_items)


def set_grocery_item_purchased(item_id, purchased):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE grocery_items SET purchased = %s WHERE id = %s",
            (1 if purchased else 0, item_id),
        )


def clear_purchased_grocery_items():
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM grocery_items WHERE purchased = 1")


def delete_grocery_item(item_id):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM grocery_items WHERE id = %s", (item_id,))


def get_low_inventory_items():
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT i.id, i.name, i.quantity, i.minimum_quantity, i.location
            FROM inventory_items i
            WHERE i.quantity <= i.minimum_quantity
            AND i.auto_grocery = TRUE
            AND i.id NOT IN (
                SELECT inventory_item_id FROM grocery_items
                WHERE inventory_item_id IS NOT NULL AND purchased = 0
            )
            ORDER BY i.name
            """
        )
        return cur.fetchall()


# ─── Calendar functions ───────────────────────────────────────────────────────

def get_upcoming_events(days: int = 5):
    from datetime import date, timedelta
    today = date.today().isoformat()
    end_date = (date.today() + timedelta(days=days)).isoformat()
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, title, event_date, notes, google_event_id
            FROM calendar_events
            WHERE event_date >= %s AND event_date <= %s
            ORDER BY event_date
            """,
            (today, end_date),
        )
        return cur.fetchall()


def get_all_calendar_events():
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, title, event_date, notes, google_event_id
            FROM calendar_events ORDER BY event_date
            """
        )
        return cur.fetchall()


def add_calendar_event(title, event_date, notes, google_event_id=None):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO calendar_events (title, event_date, notes, google_event_id)
            VALUES (%s, %s, %s, %s) RETURNING id
            """,
            (title, event_date, notes, google_event_id),
        )
        return cur.fetchone()[0]


def update_calendar_event_google_id(event_id, google_event_id):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE calendar_events SET google_event_id = %s WHERE id = %s",
            (google_event_id, event_id),
        )


def delete_calendar_event(event_id):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT google_event_id FROM calendar_events WHERE id = %s", (event_id,)
        )
        row = cur.fetchone()
        google_event_id = row[0] if row else None
        cur.execute("DELETE FROM calendar_events WHERE id = %s", (event_id,))
        return google_event_id


def upsert_google_calendar_event(google_event_id, title, event_date, notes):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM calendar_events WHERE google_event_id = %s",
            (google_event_id,),
        )
        existing = cur.fetchone()
        if existing:
            cur.execute(
                """
                UPDATE calendar_events
                SET title = %s, event_date = %s, notes = %s
                WHERE google_event_id = %s
                """,
                (title, event_date, notes, google_event_id),
            )
        else:
            cur.execute(
                """
                INSERT INTO calendar_events (title, event_date, notes, google_event_id)
                VALUES (%s, %s, %s, %s)
                """,
                (title, event_date, notes, google_event_id),
            )
