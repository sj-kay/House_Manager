import streamlit as st

from database import get_inventory_items, update_inventory_quantity, delete_inventory_item, add_grocery_item, get_grocery_items


_ITEM_ROW_CSS = """<style>
[class*="st-key-item_card_"] .stMarkdown p {
    margin-bottom: 0 !important;
    line-height: 1.5 !important;
}
[class*="st-key-item_card_"] {
    padding-top: 2px !important;
    padding-bottom: 2px !important;
    border-bottom: 1px solid rgba(49,51,63,0.1);
    margin-bottom: 0 !important;
}
[class*="st-key-item_card_"] + div {
    margin-top: 0 !important;
}
[class*="st-key-item_card_"] button {
    min-width: unset !important;
    padding-left: 6px !important;
    padding-right: 6px !important;
}
[class*="st-key-item_card_"] [data-testid="stHorizontalBlock"] {
    flex-wrap: nowrap !important;
    gap: 2px !important;
}
</style>"""


def _add_to_grocery(item_id, name, location):
    already = any(g[4] == item_id and not g[5] for g in get_grocery_items())
    if already:
        st.toast(f"{name} is already on your list")
    else:
        add_grocery_item(name, 1, location, item_id)
        st.toast(f"Added {name} to grocery list")


def _select_item(item_id):
    st.session_state.selected_inventory_item = item_id


def _go_edit(item_id):
    st.session_state.inventory_item_focus = "edit"
    st.session_state.selected_inventory_item = item_id


def _go_qr(item_id):
    st.session_state.inventory_item_focus = "qr"
    st.session_state.selected_inventory_item = item_id


def _decrement_item(item_id, quantity):
    if quantity > 0:
        update_inventory_quantity(item_id, quantity - 1)


def _increment_item(item_id, quantity):
    update_inventory_quantity(item_id, quantity + 1)


@st.dialog("Delete item")
def _confirm_delete(item_id, name):
    st.write(f"Delete **{name}**? This cannot be undone.")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Delete", type="primary", key=f"confirm_del_{item_id}", width="stretch"):
            delete_inventory_item(item_id)
            st.session_state.pop("pending_delete_item", None)
            st.rerun()
    with col2:
        if st.button("Cancel", key=f"cancel_del_{item_id}", width="stretch"):
            st.session_state.pop("pending_delete_item", None)
            st.rerun()


def _go_back():
    st.session_state.pop("inventory_location_filter", None)
    st.session_state.inventory_action = "browse"


def show_inventory_lookup():
    location_filter = st.session_state.get("inventory_location_filter")

    # Header row: back button + title
    col_back, col_title = st.columns([1, 5], wrap=False)
    with col_back:
        if st.button(":material/arrow_back:", key="lookup_back"):
            _go_back()
            st.rerun()
    with col_title:
        if location_filter:
            st.subheader(location_filter)
        else:
            st.subheader("All items")

    # Search input
    search_text = st.text_input(
        "Search",
        value=st.session_state.pop("inventory_search_prefill", ""),
        placeholder="Search items...",
        label_visibility="collapsed",
    )

    # Load and filter items
    inventory_items = get_inventory_items()
    filtered = []
    for item in inventory_items:
        item_id, name, location, quantity, minimum_quantity, auto_grocery = item
        if location_filter and location != location_filter:
            continue
        if search_text:
            s = search_text.lower().strip()
            if s not in name.lower() and s not in location.lower():
                continue
        filtered.append(item)

    st.space("small")
    st.html(_ITEM_ROW_CSS)

    if not filtered:
        st.caption("No items found.")
    else:
        for item in filtered:
            item_id, name, location, quantity, minimum_quantity, auto_grocery = item
            with st.container(border=False, key=f"item_card_{item_id}"):
                col1, col2 = st.columns([2, 1], wrap=False)
                with col1:
                    low = quantity <= minimum_quantity
                    label = f"**{name}** · {quantity}" if location_filter else f"**{name}** · {location} · {quantity}"
                    if low and auto_grocery:
                        label += "  :orange-background[:material/warning:]"
                    elif low and not auto_grocery:
                        label += "  :gray-background[:material/home:]"
                    st.markdown(label)
                with col2:
                    with st.container(horizontal=True):
                        st.button("−", key=f"item_dec_{item_id}", on_click=_decrement_item,
                                  args=(item_id, quantity), disabled=(quantity == 0))
                        st.button("+", key=f"item_inc_{item_id}", on_click=_increment_item,
                                  args=(item_id, quantity))
                        with st.popover(":material/more_vert:", use_container_width=False):
                            st.button("Add to grocery", icon=":material/add_shopping_cart:",
                                      key=f"menu_grocery_{item_id}", use_container_width=True,
                                      on_click=_add_to_grocery, args=(item_id, name, location))
                            st.button("Edit", icon=":material/edit:",
                                      key=f"menu_edit_{item_id}", use_container_width=True,
                                      on_click=_go_edit, args=(item_id,))
                            st.button("QR Code", icon=":material/qr_code:",
                                      key=f"menu_qr_{item_id}", use_container_width=True,
                                      on_click=_go_qr, args=(item_id,))
                            if st.button("Delete", icon=":material/delete:",
                                         key=f"menu_delete_{item_id}", use_container_width=True):
                                st.session_state.pending_delete_item = (item_id, name)

    if st.session_state.get("pending_delete_item"):
        _confirm_delete(*st.session_state.pending_delete_item)

    st.space("small")

    # Add item button — pre-fills location if filtered
    def _go_add():
        if location_filter:
            st.session_state.add_item_location_prefill = location_filter
            st.session_state.add_location_select = location_filter
        st.session_state.add_item_prefill = search_text
        st.session_state.inventory_action = "add"

    st.button("Add item", icon=":material/add:", on_click=_go_add, width="stretch")
