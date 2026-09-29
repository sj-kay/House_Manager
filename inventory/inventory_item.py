import io
import qrcode
import streamlit as st

from database import (
    get_inventory_items,
    update_inventory_quantity,
    update_inventory_item,
    delete_inventory_item,
)


def show_inventory_item(item_id):

    # Load all items and find the one matching the selected id.
    inventory_items = get_inventory_items()

    selected_item = None

    for item in inventory_items:
        if item[0] == item_id:
            selected_item = item
            break

    if selected_item is None:
        st.error("Inventory item could not be found.")
        return

    (
        item_id,
        name,
        location,
        quantity,
        minimum_quantity,
        unit,
        placement,
    ) = selected_item

    # Back button clears both the selected item and the current action,
    # returning the user to the inventory landing screen.
    if st.button("← Back"):
        st.session_state.pop("selected_inventory_item", None)
        st.session_state.pop("inventory_action", None)
        st.rerun()

    st.header(name)

    st.write(f"**Location:** {location}")
    st.write(f"**Placement:** {placement}")

    # Show a status banner based on whether quantity is above or below minimum.
    if quantity <= minimum_quantity:
        st.warning(
            f"⚠️ Low inventory — "
            f"{quantity} {unit} remaining"
        )
    else:
        st.success(
            f"✅ {quantity} {unit} in inventory"
        )

    st.divider()

    # --- Quantity ---
    # Uses update_inventory_quantity() which sets quantity to the new value.
    # This is separate from add_inventory_quantity() which adds to the existing value.
    st.subheader("Quantity")

    new_quantity = st.number_input(
        f"Quantity ({unit})",
        min_value=0,
        value=quantity,
        step=1,
        key=f"item_quantity_{item_id}",
    )

    if st.button("Update Quantity"):
        update_inventory_quantity(
            item_id,
            new_quantity,
        )

        st.success("Quantity updated.")

        st.rerun()

    st.divider()

    # --- Edit Item ---
    # Toggled via session state so the form persists across reruns.
    # Quantity is intentionally excluded here — it has its own section above.
    st.subheader("Item Details")

    if st.button("Edit Item"):
        st.session_state[f"editing_item_{item_id}"] = True

    if st.session_state.get(
        f"editing_item_{item_id}",
        False,
    ):

        with st.form(f"edit_item_form_{item_id}"):

            edited_name = st.text_input(
                "Item name",
                value=name,
            )

            edited_location = st.text_input(
                "Location",
                value=location,
            )

            edited_placement = st.text_input(
                "Placement",
                value=placement,
            )

            edited_minimum_quantity = st.number_input(
                "Minimum quantity",
                min_value=0,
                value=minimum_quantity,
                step=1,
            )

            edited_unit = st.selectbox(
                "Unit",
                [
                    "Each",
                    "Cans",
                    "Bags",
                    "Boxes",
                    "Bottles",
                    "Jars",
                    "Pounds",
                    "Other",
                ],
                index=[
                    "Each",
                    "Cans",
                    "Bags",
                    "Boxes",
                    "Bottles",
                    "Jars",
                    "Pounds",
                    "Other",
                ].index(unit),
            )

            save_changes = st.form_submit_button(
                "Save Changes"
            )

            if save_changes:

                update_inventory_item(
                    item_id,
                    edited_name,
                    edited_location,
                    edited_minimum_quantity,
                    edited_unit,
                    edited_placement,
                )

                st.session_state[
                    f"editing_item_{item_id}"
                ] = False

                st.rerun()

    # --- Delete Item ---
    # Requires confirmation before deleting. On confirm, clears both the
    # delete flag and selected_inventory_item to return to the landing screen.
    st.divider()

    st.subheader("Delete Item")

    if st.button("Delete Item"):
        st.session_state[f"deleting_item_{item_id}"] = True

    if st.session_state.get(
        f"deleting_item_{item_id}",
        False,
    ):

        st.warning(
            f"Are you sure you want to delete {name}?"
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "Yes, Delete",
                key=f"confirm_delete_{item_id}",
            ):
                delete_inventory_item(item_id)

                st.session_state.pop(
                    f"deleting_item_{item_id}",
                    None,
                )

                st.session_state.pop(
                    "selected_inventory_item",
                    None,
                )

                st.success(f"{name} was deleted.")

                st.rerun()

        with col2:
            if st.button(
                "Cancel",
                key=f"cancel_delete_{item_id}",
            ):
                st.session_state.pop(
                    f"deleting_item_{item_id}",
                    None,
                )

                st.rerun()

    # --- QR Code ---
    # Generates a QR code encoding the item's database id.
    # Scanning this code will route directly back to this item screen.
    st.divider()

    st.subheader("QR Code")

    # Generate the QR code image in memory — no file needed.
    qr = qrcode.make(str(item_id))
    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")
    buffer.seek(0)

    st.image(buffer, width=200)
    st.caption(f"Scan to open: {name}")
