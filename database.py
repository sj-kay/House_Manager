import sqlite3
from pathlib import Path


DATABASE_FILE = Path(__file__).parent / "inventory.db"


def get_connection():
    return sqlite3.connect(DATABASE_FILE)


def _migrate_cleaning_to_household(connection):
    connection.execute(
        "UPDATE inventory_items SET location = 'Household Supplies' WHERE location = 'Cleaning Supplies'"
    )


def _migrate_remove_unit_placement(connection):
    cursor = connection.execute("PRAGMA table_info(inventory_items)")
    columns = [row[1] for row in cursor.fetchall()]
    if "unit" not in columns and "placement" not in columns:
        return
    connection.execute(
        """
        CREATE TABLE inventory_items_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            minimum_quantity INTEGER NOT NULL
        )
        """
    )
    connection.execute(
        """
        INSERT INTO inventory_items_new (id, name, location, quantity, minimum_quantity)
        SELECT id, name, location, quantity, minimum_quantity FROM inventory_items
        """
    )
    connection.execute("DROP TABLE inventory_items")
    connection.execute("ALTER TABLE inventory_items_new RENAME TO inventory_items")


def create_tables():
    connection = get_connection()

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            minimum_quantity INTEGER NOT NULL
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS grocery_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            location TEXT NOT NULL DEFAULT 'Other',
            inventory_item_id INTEGER,
            purchased INTEGER NOT NULL DEFAULT 0
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS calendar_events (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            title           TEXT NOT NULL,
            event_date      TEXT NOT NULL,
            notes           TEXT,
            google_event_id TEXT
        )
        """
    )

    _migrate_cleaning_to_household(connection)
    _migrate_remove_unit_placement(connection)
    _migrate_grocery_add_location_drop_unit(connection)
    _migrate_calendar_add_google_event_id(connection)
    connection.commit()
    connection.close()

def find_inventory_item(name, location):
    connection = get_connection()

    item = connection.execute(
        """
        SELECT
            id,
            name,
            location,
            quantity,
            minimum_quantity
        FROM inventory_items
        WHERE
            LOWER(TRIM(name)) = LOWER(TRIM(?))
            AND LOWER(TRIM(location)) = LOWER(TRIM(?))
        """,
        (name, location),
    ).fetchone()

    connection.close()

    return item

def add_inventory_item(name, location, quantity, minimum_quantity):
    connection = get_connection()

    name = name.strip().title()

    existing_item = connection.execute(
        """
        SELECT id, quantity
        FROM inventory_items
        WHERE LOWER(name) = LOWER(?)
        AND LOWER(location) = LOWER(?)
        """,
        (name.strip(), location),
    ).fetchone()

    if existing_item:
        item_id, current_quantity = existing_item

        connection.execute(
            """
            UPDATE inventory_items
            SET quantity = ?
            WHERE id = ?
            """,
            (
                current_quantity + quantity,
                item_id,
            ),
        )

    else:
        connection.execute(
            """
            INSERT INTO inventory_items (name, location, quantity, minimum_quantity)
            VALUES (?, ?, ?, ?)
            """,
            (name.strip(), location, quantity, minimum_quantity),
        )

    connection.commit()
    connection.close()

def get_inventory_items():
    connection = get_connection()

    cursor = connection.execute(
        """
        SELECT
            id,
            name,
            location,
            quantity,
            minimum_quantity
        FROM inventory_items
        ORDER BY location, name
        """
    )

    items = cursor.fetchall()

    connection.close()

    return items

def update_inventory_quantity(item_id, quantity):
    """
    Updates the quantity of an inventory item onlt
    """
    connection = get_connection()

    connection.execute(
        """
        UPDATE inventory_items
        SET quantity = ?
        WHERE id = ?
        """,
        (quantity, item_id),
    )

    connection.commit()
    connection.close()

def add_inventory_quantity(item_id, quantity_to_add):
    """
    Adds a quantity to an existing inventory item.
    """
    connection = get_connection()

    connection.execute(
        """
        UPDATE inventory_items
        SET quantity = quantity + ?
        WHERE id = ?
        """,
        (
            quantity_to_add,
            item_id,
        ),
    )

    connection.commit()
    connection.close()

def update_inventory_item(item_id, edited_name, edited_location, edited_minimum_quantity):
    connection = get_connection()

    connection.execute(
        """
        UPDATE inventory_items
        SET
            name = ?,
            location = ?,
            minimum_quantity = ?
        WHERE id = ?
        """,
        (edited_name, edited_location, edited_minimum_quantity, item_id),
    )

    connection.commit()
    connection.close()

def delete_inventory_item(item_id):
    connection = get_connection()

    connection.execute(
        """
        DELETE FROM inventory_items
        WHERE id = ?
        """,
        (item_id,),
    )

    connection.commit()
    connection.close()


def _migrate_grocery_add_location_drop_unit(connection):
    cursor = connection.execute("PRAGMA table_info(grocery_items)")
    columns = [row[1] for row in cursor.fetchall()]
    if "location" in columns and "unit" not in columns:
        return
    connection.execute(
        """
        CREATE TABLE grocery_items_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            location TEXT NOT NULL DEFAULT 'Other',
            inventory_item_id INTEGER,
            purchased INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    if "unit" in columns:
        connection.execute(
            """
            INSERT INTO grocery_items_new (id, name, quantity, inventory_item_id, purchased)
            SELECT id, name, quantity, inventory_item_id, purchased FROM grocery_items
            """
        )
    else:
        connection.execute(
            """
            INSERT INTO grocery_items_new (id, name, quantity, location, inventory_item_id, purchased)
            SELECT id, name, quantity, location, inventory_item_id, purchased FROM grocery_items
            """
        )
    connection.execute("DROP TABLE grocery_items")
    connection.execute("ALTER TABLE grocery_items_new RENAME TO grocery_items")



# ─── Grocery functions ────────────────────────────────────────────────────────

def get_grocery_items():
    connection = get_connection()

    items = connection.execute(
        """
        SELECT
            id,
            name,
            quantity,
            location,
            inventory_item_id,
            purchased
        FROM grocery_items
        ORDER BY location, purchased, name
        """
    ).fetchall()

    connection.close()

    return items


def add_grocery_item(name, quantity, location, inventory_item_id=None):
    connection = get_connection()

    connection.execute(
        """
        INSERT INTO grocery_items (name, quantity, location, inventory_item_id)
        VALUES (?, ?, ?, ?)
        """,
        (name, quantity, location, inventory_item_id),
    )

    connection.commit()
    connection.close()


def sync_low_stock_to_grocery():
    connection = get_connection()

    low_items = connection.execute(
        """
        SELECT i.id, i.name, i.quantity, i.minimum_quantity, i.location
        FROM inventory_items i
        WHERE i.quantity <= i.minimum_quantity
        AND i.id NOT IN (
            SELECT inventory_item_id
            FROM grocery_items
            WHERE inventory_item_id IS NOT NULL
            AND purchased = 0
        )
        """
    ).fetchall()

    for item_id, name, quantity, minimum_quantity, location in low_items:
        needed = max(1, minimum_quantity - quantity)
        connection.execute(
            """
            INSERT INTO grocery_items (name, quantity, location, inventory_item_id)
            VALUES (?, ?, ?, ?)
            """,
            (name, needed, location, item_id),
        )

    connection.commit()
    connection.close()
    return len(low_items)


def set_grocery_item_purchased(item_id, purchased):
    connection = get_connection()

    connection.execute(
        """
        UPDATE grocery_items
        SET purchased = ?
        WHERE id = ?
        """,
        (1 if purchased else 0, item_id),
    )

    connection.commit()
    connection.close()


def clear_purchased_grocery_items():
    connection = get_connection()

    connection.execute(
        """
        DELETE FROM grocery_items
        WHERE purchased = 1
        """
    )

    connection.commit()
    connection.close()


def delete_grocery_item(item_id):
    connection = get_connection()

    connection.execute(
        """
        DELETE FROM grocery_items
        WHERE id = ?
        """,
        (item_id,),
    )

    connection.commit()
    connection.close()


def get_low_inventory_items():
    """Returns inventory items where quantity is at or below minimum,
    excluding those already on the grocery list."""
    connection = get_connection()

    items = connection.execute(
        """
        SELECT
            i.id,
            i.name,
            i.quantity,
            i.minimum_quantity,
            i.location
        FROM inventory_items i
        WHERE i.quantity <= i.minimum_quantity
        AND i.id NOT IN (
            SELECT inventory_item_id
            FROM grocery_items
            WHERE inventory_item_id IS NOT NULL
            AND purchased = 0
        )
        ORDER BY i.name
        """
    ).fetchall()

    connection.close()

    return items


def _migrate_calendar_add_google_event_id(connection):
    cursor = connection.execute("PRAGMA table_info(calendar_events)")
    columns = [row[1] for row in cursor.fetchall()]
    if "google_event_id" not in columns:
        connection.execute("ALTER TABLE calendar_events ADD COLUMN google_event_id TEXT")


def get_upcoming_events(days: int = 5):
    from datetime import date, timedelta
    connection = get_connection()
    today = date.today().isoformat()
    end_date = (date.today() + timedelta(days=days)).isoformat()
    items = connection.execute(
        """
        SELECT id, title, event_date, notes, google_event_id
        FROM calendar_events
        WHERE event_date >= ? AND event_date <= ?
        ORDER BY event_date
        """,
        (today, end_date),
    ).fetchall()
    connection.close()
    return items


def get_all_calendar_events():
    connection = get_connection()
    items = connection.execute(
        """
        SELECT id, title, event_date, notes, google_event_id
        FROM calendar_events
        ORDER BY event_date
        """
    ).fetchall()
    connection.close()
    return items


def add_calendar_event(title, event_date, notes, google_event_id=None):
    connection = get_connection()
    cursor = connection.execute(
        """
        INSERT INTO calendar_events (title, event_date, notes, google_event_id)
        VALUES (?, ?, ?, ?)
        """,
        (title, event_date, notes, google_event_id),
    )
    new_id = cursor.lastrowid
    connection.commit()
    connection.close()
    return new_id


def update_calendar_event_google_id(event_id, google_event_id):
    connection = get_connection()
    connection.execute(
        "UPDATE calendar_events SET google_event_id = ? WHERE id = ?",
        (google_event_id, event_id),
    )
    connection.commit()
    connection.close()


def delete_calendar_event(event_id):
    connection = get_connection()
    row = connection.execute(
        "SELECT google_event_id FROM calendar_events WHERE id = ?", (event_id,)
    ).fetchone()
    google_event_id = row[0] if row else None
    connection.execute("DELETE FROM calendar_events WHERE id = ?", (event_id,))
    connection.commit()
    connection.close()
    return google_event_id


def upsert_google_calendar_event(google_event_id, title, event_date, notes):
    connection = get_connection()
    existing = connection.execute(
        "SELECT id FROM calendar_events WHERE google_event_id = ?", (google_event_id,)
    ).fetchone()
    if existing:
        connection.execute(
            """
            UPDATE calendar_events
            SET title = ?, event_date = ?, notes = ?
            WHERE google_event_id = ?
            """,
            (title, event_date, notes, google_event_id),
        )
    else:
        connection.execute(
            """
            INSERT INTO calendar_events (title, event_date, notes, google_event_id)
            VALUES (?, ?, ?, ?)
            """,
            (title, event_date, notes, google_event_id),
        )
    connection.commit()
    connection.close()

