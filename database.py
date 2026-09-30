import sqlite3
from pathlib import Path


DATABASE_FILE = Path(__file__).parent / "inventory.db"


def get_connection():
    return sqlite3.connect(DATABASE_FILE)


def create_tables():
    connection = get_connection()

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            minimum_quantity INTEGER NOT NULL,
            unit TEXT NOT NULL,
            placement TEXT NOT NULL
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS grocery_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit TEXT NOT NULL,
            inventory_item_id INTEGER,
            purchased INTEGER NOT NULL DEFAULT 0
        )
        """
    )

    connection.commit()
    connection.close()

def find_inventory_item(name, location, placement):
    connection = get_connection()

    item = connection.execute(
        """
        SELECT
            id,
            name,
            location,
            quantity,
            minimum_quantity,
            unit,
            placement
        FROM inventory_items
        WHERE
            LOWER(TRIM(name)) = LOWER(TRIM(?))
            AND LOWER(TRIM(location)) = LOWER(TRIM(?))
            AND LOWER(TRIM(placement)) = LOWER(TRIM(?))
        """,
        (
            name,
            location,
            placement,
        ),
    ).fetchone()

    connection.close()

    return item

def add_inventory_item(
    name,
    location,
    quantity,
    minimum_quantity,
    unit,
    placement,
):
    connection = get_connection()

    # Normalize name to title case and trim whitespace.
    name = name.strip().title()

    existing_item = connection.execute(
        """
        SELECT id, quantity
        FROM inventory_items
        WHERE LOWER(name) = LOWER(?)
        """,
        (name.strip(),),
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
            INSERT INTO inventory_items (
                name,
                location,
                quantity,
                minimum_quantity,
                unit,
                placement
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                name.strip(),
                location,
                quantity,
                minimum_quantity,
                unit,
                placement,
            ),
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
            minimum_quantity,
            unit,
            placement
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

def update_inventory_item(
    item_id,
    edited_name,
    edited_location,
    edited_minimum_quantity,
    edited_unit,
    edited_placement,
):
    """
    Updates the item itself for editing things like a name or location- things that rarely change.
    """
    connection = get_connection()

    connection.execute(
        """
        UPDATE inventory_items
        SET
            name = ?,
            location = ?,
            minimum_quantity = ?,
            unit = ?,
            placement = ?
        WHERE id = ?
        """,
        (
            edited_name,
            edited_location,
            edited_minimum_quantity,
            edited_unit,
            edited_placement,
            item_id,
        ),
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


# ─── Grocery functions ────────────────────────────────────────────────────────

def get_grocery_items():
    connection = get_connection()

    items = connection.execute(
        """
        SELECT
            id,
            name,
            quantity,
            unit,
            inventory_item_id,
            purchased
        FROM grocery_items
        ORDER BY purchased, name
        """
    ).fetchall()

    connection.close()

    return items


def add_grocery_item(name, quantity, unit, inventory_item_id=None):
    connection = get_connection()

    connection.execute(
        """
        INSERT INTO grocery_items (name, quantity, unit, inventory_item_id)
        VALUES (?, ?, ?, ?)
        """,
        (name, quantity, unit, inventory_item_id),
    )

    connection.commit()
    connection.close()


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
            i.unit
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
