import streamlit as st

from database import create_tables
from inventory.inventory import show_inventory

st.set_page_config(initial_sidebar_state="collapsed")

create_tables()

def close_sidebar():
    # Injects JS to click Streamlit's sidebar close button after navigation.
    st.html(
        "<script>window.parent.document.querySelector("
        "'[data-testid=\"stSidebarCollapseButton\"]').click();</script>",
        unsafe_allow_javascript=True,
    )

st.title("🏠 House Manager")

# ── Sidebar navigation ────────────────────────────────────────────────────────
# On mobile this appears as a hamburger menu (≡) in the top left.
# Selecting a menu item sets session state which the section modules read.

with st.sidebar:

    st.header("Menu")

    # ── Inventory ──
    st.subheader("📦 Inventory")

    if st.button("🔎 Find Item", key="nav_find"):
        st.session_state.section = "inventory"
        st.session_state.inventory_action = "find"
        st.session_state.pop("selected_inventory_item", None)
        close_sidebar()

    if st.button("📷 Scan Item", key="nav_scan"):
        st.session_state.section = "inventory"
        st.session_state.inventory_action = "scan"
        st.session_state.pop("selected_inventory_item", None)
        close_sidebar()

    # ── Grocery ──
    st.subheader("🛒 Grocery")

    if st.button("📋 Grocery List", key="nav_grocery"):
        st.session_state.section = "grocery"
        close_sidebar()

    # ── Maintenance ──
    st.subheader("🔧 Maintenance")

    if st.button("🔧 Maintenance", key="nav_maintenance"):
        st.session_state.section = "maintenance"
        close_sidebar()

# ── Main content area ─────────────────────────────────────────────────────────
# Render the appropriate section based on sidebar selection.

section = st.session_state.get("section", "inventory")

if section == "inventory":
    show_inventory()

elif section == "grocery":
    st.header("🛒 Grocery List")
    st.info("Grocery list coming soon!")

elif section == "maintenance":
    st.header("🔧 Maintenance")
    st.info("Maintenance coming soon!")
