from collections import Counter
import streamlit as st

from database import get_inventory_items
from inventory.inventory_lookup import show_inventory_lookup
from inventory.inventory_item import show_inventory_item
from inventory.inventory_form import show_inventory_form
from inventory.inventory_scan import show_inventory_scan


LOCATION_COLORS = {
    "Pantry":             "#D8EDCF",
    "Freezer":            "#CCDCF0",
    "Refrigerator":       "#CCDCF0",
    "Household Supplies": "#F5E0C8",
    "Other":              "#F5F0C0",
}
LOCATION_ICONS = {
    "Pantry":             ":material/shelves:",
    "Freezer":            ":material/ac_unit:",
    "Refrigerator":       ":material/kitchen:",
    "Household Supplies": ":material/home_repair_service:",
    "Other":              ":material/category:",
}
CANONICAL_LOCATIONS = ["Pantry", "Freezer", "Refrigerator", "Household Supplies", "Other"]
DEFAULT_COLOR = "#DDD4F0"
DEFAULT_ICON  = ":material/inventory_2:"


def _go_to_location(location):
    st.session_state.inventory_location_filter = location
    st.session_state.inventory_action = "find"


def _go_to_action(action):
    if action != "find":
        st.session_state.pop("inventory_location_filter", None)
    if action == "add":
        st.session_state.pop("add_location_select", None)
    st.session_state.inventory_action = action


def _build_location_css(locations):
    lines = []
    for loc in locations:
        key = _loc_key(loc)
        color = LOCATION_COLORS.get(loc, DEFAULT_COLOR)
        lines.append(f"""
    .st-key-loc_card_{key} {{
        background-color: {color} !important;
        position: relative;
        overflow: hidden;
    }}
    .st-key-loc_{key} {{
        position: absolute !important;
        inset: 0 !important;
        z-index: 10;
    }}
    .st-key-loc_{key} button {{
        position: absolute !important;
        inset: 0 !important;
        background: transparent !important;
        border: none !important;
        color: transparent !important;
        cursor: pointer !important;
        min-width: unset !important;
    }}""")
    return f"<style>{''.join(lines)}</style>"


def _loc_key(location):
    return location.lower().replace(" ", "_")


def show_inventory_landing():
    st.title(":material/inventory_2: Inventory")

    items = get_inventory_items()
    location_counts = Counter(item[2] for item in items)
    total = len(items)

    st.caption(f"{total} item{'s' if total != 1 else ''} across {len(location_counts)} location{'s' if len(location_counts) != 1 else ''}")

    with st.form("landing_search", border=False):
        col1, col2 = st.columns([5, 1])
        with col1:
            search = st.text_input("Search", placeholder="Search all inventory...", label_visibility="collapsed")
        with col2:
            submitted = st.form_submit_button(":material/search:", use_container_width=True)
        if submitted and search.strip():
            st.session_state.inventory_search_prefill = search.strip()
            st.session_state.pop("inventory_location_filter", None)
            st.session_state.inventory_action = "find"
            st.rerun()

    # Always show canonical locations (0 count if empty); append any extras
    display_counts = {loc: location_counts.get(loc, 0) for loc in CANONICAL_LOCATIONS}
    for loc, cnt in sorted(location_counts.items()):
        if loc not in display_counts:
            display_counts[loc] = cnt

    st.html(_build_location_css(display_counts.keys()))

    locations = list(display_counts.keys())
    for i in range(0, len(locations), 2):
        row = locations[i:i + 2]
        cols = st.columns(2, wrap=False)
        for col, loc in zip(cols, row):
            key = _loc_key(loc)
            count = display_counts[loc]
            icon = LOCATION_ICONS.get(loc, DEFAULT_ICON)
            with col:
                with st.container(border=True, key=f"loc_card_{key}"):
                    st.markdown(f"{icon} **{loc}**", text_alignment="center")
                    st.caption(f"{count} item{'s' if count != 1 else ''}")
                    st.button(" ", type="tertiary", key=f"loc_{key}",
                              width="stretch", on_click=_go_to_location, args=(loc,))

    st.space("small")

    with st.container(horizontal=True):
        st.button("Add item", icon=":material/add:", on_click=_go_to_action, args=("add",))
        st.button("Scan", icon=":material/qr_code_scanner:", on_click=_go_to_action, args=("scan",))
        st.button("View all", icon=":material/list:", on_click=_go_to_action, args=("find",))


def show_inventory():
    selected_item = st.session_state.get("selected_inventory_item")

    if selected_item is not None:
        show_inventory_item(selected_item)
        return

    action = st.session_state.get("inventory_action", "browse")

    if action == "browse":
        show_inventory_landing()

    elif action == "find":
        show_inventory_lookup()

    elif action == "add":
        show_inventory_form()

    elif action == "scan":
        show_inventory_scan()
