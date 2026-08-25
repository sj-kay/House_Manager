import streamlit as st

from inventory.inventory_lookup import show_inventory_lookup
from inventory.inventory_item import show_inventory_item
from inventory.inventory_form import show_inventory_form


def show_inventory():

    # If an item has been selected (from the lookup screen), go directly
    # to the item detail screen. The return exits show_inventory() so
    # nothing else on this page renders.
    selected_item = st.session_state.get(
        "selected_inventory_item"
    )

    if selected_item is not None:
        show_inventory_item(selected_item)
        return

    st.header("📦 Inventory")

    # Landing screen: two large buttons side by side.
    # Clicking a button stores the chosen action in session state,
    # which persists across Streamlit reruns.
    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "🔎\n\nFind Item",
        ):
            st.session_state.inventory_action = "find"

    with col2:
        if st.button(
            "📷\n\nScan Item",
        ):
            st.session_state.inventory_action = "scan"

    # Read the current action and render the appropriate screen below
    # the buttons.
    action = st.session_state.get(
        "inventory_action"
    )

    if action == "find":
        show_inventory_lookup()

    elif action == "add":
        show_inventory_form()

    elif action == "scan":
        # QR scanning is not yet implemented.
        st.info("QR scanning coming soon!")
