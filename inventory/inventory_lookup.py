import streamlit as st

from database import get_inventory_items


def show_inventory_lookup():

    st.subheader("🔎 Find Item")

    # Load all items from the database.
    inventory_items = get_inventory_items()

    # Free-text search — matches against name, location, or placement.
    search_text = st.text_input(
        "Search inventory",
        placeholder="Item, location, or placement...",
    )

    # Apply search filter.
    filtered_items = []

    for item in inventory_items:

        item_id, name, location, quantity, minimum_quantity, unit, placement = item

        if search_text:
            search = search_text.lower().strip()

            if (
                search not in name.lower()
                and search not in location.lower()
                and search not in placement.lower()
            ):
                continue

        filtered_items.append(item)

    st.divider()

    # Always show Add Item as New — user may want to add something
    # even when partial matches exist.
    if st.button("+ Add Item as New"):
        st.session_state.inventory_action = "add"
        st.session_state.add_item_prefill = search_text
        st.rerun()

    if not filtered_items:
        st.info("No inventory items found.")

    else:
        # Display each matching item as a row with a Select button.
        # Selecting stores the item_id in session state and reruns,
        # which routes to the item detail screen in inventory.py.
        for item in filtered_items:

            (
                item_id,
                name,
                location,
                quantity,
                minimum_quantity,
                unit,
                placement,
            ) = item

            col1, col2 = st.columns([4, 1])

            with col1:
                st.write(f"**{name}**")
                st.caption(f"{location} • {placement}")

            with col2:
                if st.button(
                    "Select",
                    key=f"select_{item_id}",
                ):
                    st.session_state.selected_inventory_item = item_id
                    st.rerun()
