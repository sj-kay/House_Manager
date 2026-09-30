import streamlit as st

from inventory.inventory_lookup import show_inventory_lookup
from inventory.inventory_item import show_inventory_item
from inventory.inventory_form import show_inventory_form
from inventory.inventory_scan import show_inventory_scan


def show_inventory():

    # If an item has been selected (from the lookup screen), go directly
    # to the item detail screen. The return exits show_inventory() so
    # nothing else on this page renders.
    selected_item = st.session_state.get("selected_inventory_item")

    if selected_item is not None:
        show_inventory_item(selected_item)
        return

    # Route to the appropriate inventory screen based on sidebar selection.
    action = st.session_state.get("inventory_action")

    if action == "find":
        show_inventory_lookup()

    elif action == "add":
        show_inventory_form()

    elif action == "scan":
        show_inventory_scan()

    else:
        # Default landing — prompt the user to use the sidebar.
        st.header("📦 Inventory")
        st.info("Use the menu to find or scan an item.")
