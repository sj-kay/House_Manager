import streamlit as st

from database import (
    add_inventory_item,
    find_inventory_item,
    add_inventory_quantity
)

# Initialize duplicate_item in session state once at module load.
# This holds the existing item if a duplicate is detected on submit.
if "duplicate_item" not in st.session_state:
    st.session_state.duplicate_item = None


def show_inventory_form():
    st.subheader("Add/Scan an Item")

    # Collect all fields needed to create a new inventory item.
    item_name = st.text_input("Item name")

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

    quantity = st.number_input(
        "Quantity",
        min_value=0,
        step=1,
    )

    minimum_quantity = st.number_input(
        "Minimum quantity",
        min_value=0,
        step=1,
    )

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

    placement = st.text_input("Placement")

    if st.button("Add Item"):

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

            st.success(f"Added {item_name}")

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
            value=quantity,
            key=f"add_quantity_{existing_id}",
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "Add to Existing",
                key=f"add_existing_{existing_id}",
            ):
                add_inventory_quantity(
                    existing_id,
                    quantity_to_add,
                )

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
