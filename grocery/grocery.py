from collections import defaultdict

import streamlit as st

from database import (
    get_grocery_items,
    add_grocery_item,
    set_grocery_item_purchased,
    delete_grocery_item,
    clear_purchased_grocery_items,
    sync_low_stock_to_grocery,
    add_inventory_quantity,
    get_inventory_items,
)

CANONICAL_LOCATIONS = ["Produce", "Pantry", "Freezer", "Refrigerator", "Household Supplies", "Other"]

_CATEGORY_COLORS = {
    "Produce":           "#C8E6C9",
    "Pantry":            "#D8EDCF",
    "Freezer":           "#CCDCF0",
    "Refrigerator":      "#CCDCF0",
    "Household Supplies":"#F5E0C8",
    "Other":             "#F5F0C0",
}

def _category_header(loc):
    color = _CATEGORY_COLORS.get(loc, "#EEE")
    st.html(
        f'<div style="background:{color};padding:4px 10px;border-radius:6px;'
        f'font-weight:600;font-size:14px;margin:10px 0 2px 0">{loc}</div>'
    )


_LIST_CSS = """<style>
[class*="st-key-grocery_row_"] .stMarkdown p {
    margin-bottom: 0 !important;
    line-height: 1.5 !important;
}
[class*="st-key-grocery_row_"] {
    padding-top: 2px !important;
    padding-bottom: 2px !important;
    border-bottom: 1px solid rgba(49,51,63,0.1);
    margin-bottom: 0 !important;
}
[class*="st-key-grocery_row_"] button {
    min-width: unset !important;
    padding-left: 6px !important;
    padding-right: 6px !important;
}
[class*="st-key-grocery_row_"] [data-testid="stHorizontalBlock"] {
    flex-wrap: nowrap !important;
    gap: 2px !important;
}
</style>"""


def _mark_purchased(item_id, inventory_item_id, quantity):
    set_grocery_item_purchased(item_id, True)
    if inventory_item_id:
        add_inventory_quantity(inventory_item_id, quantity)


def _mark_unpurchased(item_id):
    set_grocery_item_purchased(item_id, False)


@st.dialog("Remove item")
def _confirm_delete_grocery(item_id, name):
    st.write(f"Remove **{name}** from your list?")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Remove", type="primary", key=f"confirm_grocery_del_{item_id}", width="stretch"):
            delete_grocery_item(item_id)
            st.session_state.pop("pending_delete_grocery", None)
            st.rerun()
    with col2:
        if st.button("Cancel", key=f"cancel_grocery_del_{item_id}", width="stretch"):
            st.session_state.pop("pending_delete_grocery", None)
            st.rerun()


def show_grocery():
    st.title(":material/shopping_cart: Grocery")

    items = get_grocery_items()
    unpurchased = [i for i in items if not i[5]]
    purchased = [i for i in items if i[5]]

    st.caption(f"{len(unpurchased)} item{'s' if len(unpurchased) != 1 else ''} to get")

    # ── View toggle + action buttons ────────────────────────────────
    col_toggle, col_actions = st.columns([1, 2], wrap=False)
    with col_toggle:
        view_mode = st.segmented_control(
            "Purchased",
            options=[":material/visibility_off:", ":material/visibility:"],
            default=":material/visibility_off:",
            key="grocery_view_mode",
            label_visibility="collapsed",
        )
    with col_actions:
        with st.container(horizontal=True):
            if st.button("+ Add item", key="grocery_add_toggle"):
                st.session_state.grocery_show_form = not st.session_state.get("grocery_show_form", False)
            if st.button(":material/sync: Sync low stock", key="grocery_sync"):
                added = sync_low_stock_to_grocery()
                if added:
                    st.toast(f"Added {added} low-stock item{'s' if added != 1 else ''}")
                else:
                    st.toast("Nothing new to sync")
                st.rerun()

    # ── Add item form ────────────────────────────────────────────────
    if st.session_state.get("grocery_show_form"):
        with st.container(border=True):
            grocery_names = {item[1] for item in items}
            inventory_names = {item[1] for item in get_inventory_items()}
            suggestions = sorted(grocery_names | inventory_names)
            name_options = ["— New item —"] + suggestions
            name_select = st.selectbox("Item", name_options, index=0, key="grocery_name_sel")
            if name_select == "— New item —":
                new_name = st.text_input("", placeholder="Type item name", key="grocery_name_input")
            else:
                new_name = name_select
            col1, col2 = st.columns(2)
            with col1:
                new_qty = st.number_input("Qty", min_value=1, value=1, step=1, key="grocery_qty")
            with col2:
                new_location = st.selectbox("Category", CANONICAL_LOCATIONS, key="grocery_cat")
            if st.button("Add to list", use_container_width=True, key="grocery_submit"):
                if new_name and new_name.strip():
                    add_grocery_item(new_name.strip().title(), new_qty, new_location)
                    st.session_state.grocery_show_form = False
                    st.rerun()

    st.html(_LIST_CSS)

    # ── Build grouped display ────────────────────────────────────────
    if view_mode == ":material/visibility:":
        if not items:
            st.caption("Your list is empty.")
        else:
            by_location = defaultdict(list)
            for item in items:
                by_location[item[3]].append(item)

            ordered_locations = [loc for loc in CANONICAL_LOCATIONS if loc in by_location]
            ordered_locations += sorted(loc for loc in by_location if loc not in CANONICAL_LOCATIONS)

            for loc in ordered_locations:
                _category_header(loc)
                for item in by_location[loc]:
                    item_id, name, quantity, location, inventory_item_id, is_purchased = item
                    with st.container(border=False, key=f"grocery_row_{item_id}"):
                        col1, col2 = st.columns([4, 1], wrap=False)
                        with col1:
                            label = f"~~{name}~~ · {quantity}" if is_purchased else f"{name} · {quantity}"
                            st.markdown(label)
                        with col2:
                            with st.container(horizontal=True):
                                if is_purchased:
                                    st.button(
                                        ":material/undo:",
                                        key=f"grocery_uncheck_{item_id}",
                                        on_click=_mark_unpurchased,
                                        args=(item_id,),
                                    )
                                else:
                                    st.button(
                                        ":material/check:",
                                        key=f"grocery_check_{item_id}",
                                        on_click=_mark_purchased,
                                        args=(item_id, inventory_item_id, quantity),
                                    )
                                if st.button(":material/close:", key=f"grocery_del_{item_id}"):
                                    st.session_state.pending_delete_grocery = (item_id, name)

        if purchased:
            st.space("small")
            if st.button(
                ":material/delete_sweep: Clear purchased",
                key="clear_purchased",
                use_container_width=True,
            ):
                clear_purchased_grocery_items()
                st.rerun()

    else:
        if not unpurchased:
            st.caption("Your list is empty.")
        else:
            by_location = defaultdict(list)
            for item in unpurchased:
                by_location[item[3]].append(item)

            ordered_locations = [loc for loc in CANONICAL_LOCATIONS if loc in by_location]
            ordered_locations += sorted(loc for loc in by_location if loc not in CANONICAL_LOCATIONS)

            for loc in ordered_locations:
                _category_header(loc)
                for item in by_location[loc]:
                    item_id, name, quantity, location, inventory_item_id, _ = item
                    with st.container(border=False, key=f"grocery_row_{item_id}"):
                        col1, col2 = st.columns([4, 1], wrap=False)
                        with col1:
                            st.markdown(f"{name} · {quantity}")
                        with col2:
                            with st.container(horizontal=True):
                                st.button(
                                    ":material/check:",
                                    key=f"grocery_check_{item_id}",
                                    on_click=_mark_purchased,
                                    args=(item_id, inventory_item_id, quantity),
                                )
                                if st.button(":material/close:", key=f"grocery_del_{item_id}"):
                                    st.session_state.pending_delete_grocery = (item_id, name)

        if purchased:
            st.space("small")
            with st.expander(f":material/check_circle: Purchased ({len(purchased)})"):
                for item in purchased:
                    item_id, name, quantity, location, inventory_item_id, _ = item
                    with st.container(border=False, key=f"grocery_row_{item_id}"):
                        col1, col2 = st.columns([4, 1], wrap=False)
                        with col1:
                            st.markdown(f"~~{name}~~ · {quantity}")
                        with col2:
                            with st.container(horizontal=True):
                                st.button(
                                    ":material/undo:",
                                    key=f"grocery_uncheck_{item_id}",
                                    on_click=_mark_unpurchased,
                                    args=(item_id,),
                                )
                                if st.button(":material/close:", key=f"grocery_del_p_{item_id}"):
                                    st.session_state.pending_delete_grocery = (item_id, name)

                st.space("small")
                if st.button(
                    ":material/delete_sweep: Clear purchased",
                    key="clear_purchased",
                    use_container_width=True,
                ):
                    clear_purchased_grocery_items()
                    st.rerun()

    if st.session_state.get("pending_delete_grocery"):
        _confirm_delete_grocery(*st.session_state.pending_delete_grocery)
