import streamlit as st

from database import (
    add_inventory_item,
    find_inventory_item,
    add_inventory_quantity,
    get_inventory_items,
)

if "duplicate_item" not in st.session_state:
    st.session_state.duplicate_item = None


def show_inventory_form():
    # Guard: ensure session state keys are always initialized.
    if "duplicate_item" not in st.session_state:
        st.session_state.duplicate_item = None

    st.subheader("Add an Item")

    inventory_items = get_inventory_items()

    # Pre-fill item name from search text if coming from lookup screen.
    prefill = st.session_state.pop("add_item_prefill", "")

    with st.form("add_item_form"):

        # Item name — plain text, title case applied on save.
        item_name = st.text_input("Item name", value=prefill)

        # Location and unit side by side.
        col1, col2 = st.columns(2)

        with col1:
            location = st.selectbox(
                "Location",
                [
                    "Pantry",
                    "Freezer",
                    "Refrigerator",
                    "Cleaning Supplies",
                    "Other",
                ],
            )

        with col2:
            unit = st.selectbox(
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
            )

        # Quantity and minimum side by side.
        col3, col4 = st.columns(2)

        with col3:
            quantity = st.number_input(
                "Quantity",
                min_value=0,
                step=1,
            )

        with col4:
            minimum_quantity = st.number_input(
                "Minimum",
                min_value=0,
                step=1,
            )

        # Placement dropdown filtered to selected location.
        location_placements = sorted({
            item[6] for item in inventory_items
            if item[2] == location
        })
        placement_options = ["New placement..."] + location_placements

        placement_choice = st.selectbox("Placement", placement_options)

        if placement_choice == "New placement...":
            placement = st.text_input("Enter placement")
        else:
            placement = placement_choice

        submitted = st.form_submit_button("Add Item")

    if submitted:

        # Before inserting, check if the same name/location/placement
        # already exists (case-insensitive, trims whitespace).
        existing_item = find_inventory_item(
            item_name,
            location,
            placement,
        )

        if existing_item:
            # Store the duplicate in session state so the prompt
            # survives the rerun that happens when widgets change.
            st.session_state.duplicate_item = existing_item

        else:
            add_inventory_item(
                name=item_name,
                location=location,
                quantity=quantity,
                minimum_quantity=minimum_quantity,
                unit=unit,
                placement=placement,
            )

            st.success(f"Added {item_name.strip().title()}")
            st.rerun()

    # If a duplicate was found, show a prompt asking whether to
    # add to the existing quantity or cancel.
    if st.session_state.duplicate_item:

        (
            existing_id,
            existing_name,
            existing_location,
            existing_quantity,
            existing_minimum_quantity,
            existing_unit,
            existing_placement,
        ) = st.session_state.duplicate_item

        st.warning(
            f"{existing_name} already exists in "
            f"{existing_location} / {existing_placement}."
        )

        st.info(
            f"Current quantity: "
            f"{existing_quantity} {existing_unit}"
        )

        quantity_to_add = st.number_input(
            f"How many {existing_unit} are you adding?",
            min_value=0,
            step=1,
            value=int(quantity),
            key=f"add_quantity_{existing_id}",
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "Add to Existing",
                key=f"add_existing_{existing_id}",
            ):
                add_inventory_quantity(existing_id, quantity_to_add)
                st.session_state.duplicate_item = None
                st.success(
                    f"Added {quantity_to_add} "
                    f"{existing_unit} to {existing_name}."
                )
                st.rerun()

        with col2:
            if st.button(
                "Cancel",
                key=f"cancel_existing_{existing_id}",
            ):
                st.session_state.duplicate_item = None
                st.rerun()
