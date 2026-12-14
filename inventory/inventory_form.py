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
    if "duplicate_item" not in st.session_state:
        st.session_state.duplicate_item = None

    st.subheader("Add an Item")

    if st.button(":material/arrow_back: Back", key="form_back"):
        st.session_state.inventory_action = "find"
        st.rerun()

    inventory_items = get_inventory_items()

    prefill = st.session_state.pop("add_item_prefill", "")

    with st.form("add_item_form"):

        item_name = st.text_input("Item name", value=prefill)

        _LOCATIONS = ["Pantry", "Freezer", "Refrigerator", "Household Supplies", "Other"]
        if "add_item_location_prefill" in st.session_state:
            st.session_state.add_location_select = st.session_state.pop("add_item_location_prefill")
        elif "add_location_select" not in st.session_state:
            st.session_state.add_location_select = "Pantry"
        location = st.selectbox("Location", _LOCATIONS, key="add_location_select")

        col1, col2 = st.columns(2)

        with col1:
            quantity = st.number_input(
                "Quantity",
                min_value=0,
                value=1,
                step=1,
            )

        with col2:
            minimum_quantity = st.number_input(
                "Minimum",
                min_value=0,
                step=1,
            )

        default_auto_grocery = st.session_state.get("add_location_select", "Pantry") != "Freezer"
        auto_grocery = st.toggle(
            "Add to grocery list when low",
            value=default_auto_grocery,
            help="Off = track quantity only, won't appear on grocery list",
        )

        submitted = st.form_submit_button("Add Item")

    if submitted:
        existing_item = find_inventory_item(item_name, location)

        if existing_item:
            st.session_state.duplicate_item = existing_item

        else:
            add_inventory_item(
                name=item_name,
                location=location,
                quantity=quantity,
                minimum_quantity=minimum_quantity,
                auto_grocery=auto_grocery,
            )

            st.session_state.inventory_location_filter = location
            st.session_state.inventory_action = "find"
            st.rerun()

    if st.session_state.duplicate_item:

        (
            existing_id,
            existing_name,
            existing_location,
            existing_quantity,
            existing_minimum_quantity,
        ) = st.session_state.duplicate_item

        st.warning(
            f"{existing_name} already exists in {existing_location}."
        )

        st.info(f"Current quantity: {existing_quantity}")

        quantity_to_add = st.number_input(
            "How many are you adding?",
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
                    f"Added {quantity_to_add} to {existing_name}."
                )
                st.rerun()

        with col2:
            if st.button(
                "Cancel",
                key=f"cancel_existing_{existing_id}",
            ):
                st.session_state.duplicate_item = None
                st.rerun()
