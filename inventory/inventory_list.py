import streamlit as st

from database import (
    get_inventory_items,
    update_inventory_quantity,
    update_inventory_item,
    delete_inventory_item,
)

def show_inventory_list():
    st.subheader("Current Inventory")

    inventory_items = get_inventory_items()

    #-------------------------
    # Filters
    #-------------------------
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        search_text = st.text_input(
            "🔎 Search Inventory",
            placeholder="Item, location, or placement...",
        )

    with col2:
        locations = sorted(
            {item[2] for item in inventory_items}
        )

        location_filter = st.selectbox(
            "Location",
            ["All"] + locations,
        )

    with col3:
        placements = sorted(
            {item[6] for item in inventory_items}
        )

        placement_filter = st.selectbox(
            "Placement",
            ["All"] + placements,
        )

    with col4:
        status_filter = st.selectbox(
            "Status",
            [
                "All",
                "Good",
                "Low",
            ],
        )

    current_location = None

    filtered_items = []

    for item in inventory_items:

        item_id, name, location, quantity, minimum_quantity, unit, placement = item

        # Search by name
        if search_text:
            if (
                search_text.lower() not in name.lower()
                and search_text not in location.lower()
                and search_text not in placement.lower()
                ):
                continue

        # Filter by location
        if location_filter != "All":
            if location != location_filter:
                continue

        # Filter by location
        if placement_filter != "All":
            if placement != placement_filter:
                continue

        # Filter by status
        if status_filter == "Low":
            if quantity > minimum_quantity:
                continue

        if status_filter == "Good":
            if quantity <= minimum_quantity:
                continue

        filtered_items.append(item)

    #------------------
    # DISPLAY ITEMS
    # -------------------
    if len(filtered_items<1):
        st.button("Add New", key=f"update_quantity_{item_id}")
    for item in filtered_items:
        item_id, name, location, quantity, minimum_quantity, unit, placement = item

        if location != current_location:
            st.subheader(location)
            current_location = location

        if quantity <= minimum_quantity:
            status = "⚠️ Low"
        else:
            status = "✅ Good"

        st.write(f"**{name}**")
        st.write(f"Placement: {placement}")
        st.write(f"Status: {status}")

        # When Update quantity is selected
        new_quantity = st.number_input(
            f"Quantity ({unit})",
            min_value=0,
            value=quantity,
            step=1,
            key=f"quantity_{item_id}",
        )

        if st.button("Update Quantity", key=f"update_quantity_{item_id}"):
            update_inventory_quantity(item_id, new_quantity)
            st.rerun()

        if st.button("Edit", key=f"edit_{item_id}"):
            st.session_state[f"editing_{item_id}"] = True

        if st.button("Delete", key=f"delete_{item_id}"):
            st.session_state[f"deleting_{item_id}"] = True

    # WHEN DELETE IS SELECTED
        if st.session_state.get(f"deleting_{item_id}", False):
            st.warning(f"Are you sure you want to delete {name}?")

            if st.button(
                "Yes, Delete",
                key=f"confirm_delete_{item_id}",
            ):
                delete_inventory_item(item_id)

                st.session_state[f"deleting_{item_id}"] = False
                st.rerun()

            if st.button(
                "Cancel",
                key=f"cancel_delete_{item_id}",
            ):
                st.session_state[f"deleting_{item_id}"] = False
                st.rerun()

    # WHEN EDIT IS SELECTED
        if st.session_state.get(f"editing_{item_id}", False):
            with st.form(f"edit_form_{item_id}"):
                edited_name = st.text_input(
                    "Item name",
                    value=name,
                )

                edited_location = st.selectbox(
                    "Location",
                    [
                        "Pantry",
                        "Freezer",
                        "Refrigerator",
                        "Cleaning Supplies",
                        "Other",
                    ],
                    index=[
                        "Pantry",
                        "Freezer",
                        "Refrigerator",
                        "Cleaning Supplies",
                        "Other",
                    ].index(location),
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

                edited_placement = st.text_input(
                    "Placement",
                    value=placement,
                )

                save_changes = st.form_submit_button("Save Changes")

                if save_changes:
                    update_inventory_item(
                        item_id,
                        edited_name,
                        edited_location,
                        edited_minimum_quantity,
                        edited_unit,
                        edited_placement,
                    )

                    st.session_state[f"editing_{item_id}"] = False
                    st.rerun()

        st.divider()


