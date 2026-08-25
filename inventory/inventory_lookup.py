import streamlit as st

from database import get_inventory_items


def show_inventory_lookup():

    st.subheader("🔎 Find Item")

    # Load all items from the database.
    inventory_items = get_inventory_items()

    # Free-text search box — matches against name, location, or placement.
    search_text = st.text_input(
        "Search inventory",
        placeholder="Item, location, or placement...",
    )

    # Build unique sorted lists of locations and placements from
    # existing data so the dropdowns only show what's actually in use.
    locations = sorted(
        {item[2] for item in inventory_items}
    )

    placements = sorted(
        {item[6] for item in inventory_items}
    )

    location_filter = st.selectbox(
        "Location",
        ["All"] + locations,
    )

    placement_filter = st.selectbox(
        "Placement",
        ["All"] + placements,
    )

    # Apply filters — each condition can skip (continue) an item.
    # An item must pass all active filters to appear in results.
    filtered_items = []

    for item in inventory_items:

        item_id, name, location, quantity, minimum_quantity, unit, placement = item

        # Text search checks name, location, and placement.
        if search_text:
            search = search_text.lower().strip()

            if (
                search not in name.lower()
                and search not in location.lower()
                and search not in placement.lower()
            ):
                continue

        if location_filter != "All":
            if location != location_filter:
                continue

        if placement_filter != "All":
            if placement != placement_filter:
                continue

        filtered_items.append(item)

    st.divider()

    if not filtered_items:

        st.info("No inventory items found.")

        # If nothing matches, offer to create the item instead.
        if st.button("+ Add Item as New"):
            st.session_state.inventory_action = "add"
            st.rerun()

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
