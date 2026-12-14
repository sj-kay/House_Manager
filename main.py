import streamlit as st

from database import create_tables
from home import show_home
from inventory.inventory import show_inventory
from grocery.grocery import show_grocery
from gcal.calendar_view import show_calendar
from agent.agent import show_agent

st.set_page_config(
    page_title="House Manager",
    page_icon="🏠",
    initial_sidebar_state="collapsed",
)

create_tables()

# Prevent iOS auto-zoom on input focus
st.html("""<style>
input, textarea, select { font-size: 16px !important; }
</style>""")

# Initialize navigation — default to home on first load
if "section" not in st.session_state:
    st.session_state.section = "home"


def _on_nav_change():
    # Clear inventory sub-state when navigating to inventory from the nav bar
    if st.session_state.section == "inventory":
        st.session_state.inventory_action = "browse"
        st.session_state.pop("selected_inventory_item", None)


st.segmented_control(
    "Navigation",
    options=["home", "inventory", "grocery", "calendar", "agent", "maintenance"],
    format_func=lambda x: {
        "home":        ":material/home: Home",
        "inventory":   ":material/inventory_2: Inventory",
        "grocery":     ":material/shopping_cart: Grocery",
        "calendar":    ":material/calendar_today: Calendar",
        "agent":       ":material/smart_toy: Assistant",
        "maintenance": ":material/build: Maintenance",
    }[x],
    label_visibility="collapsed",
    key="section",
    on_change=_on_nav_change,
)

section = st.session_state.get("section") or "home"

if section == "home":
    show_home()

elif section == "inventory":
    show_inventory()

elif section == "grocery":
    show_grocery()

elif section == "agent":
    show_agent()

elif section == "maintenance":
    st.header(":material/build: Maintenance")
    st.info("Maintenance coming soon!")

elif section == "garden":
    st.header(":material/yard: Garden")
    st.info("Garden coming soon!")

elif section == "documents":
    st.header(":material/folder: Documents")
    st.info("Documents coming soon!")

elif section == "calendar":
    show_calendar()
