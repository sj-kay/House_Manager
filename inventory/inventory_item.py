import io
import qrcode
import streamlit as st

from database import (
    get_inventory_items,
    update_inventory_quantity,
    update_inventory_item,
    delete_inventory_item,
)


@st.dialog("Delete item")
def _confirm_delete(item_id, name):
    st.write(f"Are you sure you want to delete **{name}**? This cannot be undone.")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Delete", type="primary", key=f"confirm_del_{item_id}", width="stretch"):
            delete_inventory_item(item_id)
            st.session_state.pop("selected_inventory_item", None)
            st.rerun()
    with col2:
        if st.button("Cancel", key=f"cancel_del_{item_id}", width="stretch"):
            st.rerun()


def show_inventory_item(item_id):
    inventory_items = get_inventory_items()

    selected_item = None
    for item in inventory_items:
        if item[0] == item_id:
            selected_item = item
            break

    if selected_item is None:
        st.error("Item not found.")
        return

    item_id, name, location, quantity, minimum_quantity, auto_grocery = selected_item
    focus = st.session_state.pop("inventory_item_focus", None)

    if st.button(":material/arrow_back: Back", key="item_back"):
        st.session_state.pop("selected_inventory_item", None)
        st.rerun()

    st.header(name)

    # Stock status
    if quantity <= minimum_quantity:
        st.warning(f":material/warning: Low stock — {quantity} remaining")
    else:
        st.success(f":material/check_circle: {quantity} in stock")

    st.space("small")

    # Quantity update
    st.subheader("Quantity")
    with st.container(horizontal=True, vertical_alignment="bottom"):
        new_quantity = st.number_input(
            "Quantity",
            min_value=0,
            value=quantity,
            step=1,
            key=f"item_qty_{item_id}",
        )
        if st.button("Update", key=f"update_qty_{item_id}"):
            update_inventory_quantity(item_id, new_quantity)
            st.success("Updated.")
            st.rerun()

    st.space("small")

    # Edit item details
    with st.expander(":material/edit: Edit details", expanded=(focus == "edit")):
        with st.form(f"edit_form_{item_id}"):
            _LOCATION_OPTIONS = ["Pantry", "Freezer", "Refrigerator", "Household Supplies", "Other"]
            edited_name = st.text_input("Item name", value=name)
            edited_location = st.selectbox(
                "Location",
                _LOCATION_OPTIONS,
                index=_LOCATION_OPTIONS.index(location) if location in _LOCATION_OPTIONS else 0,
            )
            edited_min = st.number_input("Minimum quantity", min_value=0, value=minimum_quantity, step=1)
            edited_auto_grocery = st.toggle(
                "Add to grocery list when low",
                value=bool(auto_grocery),
                help="Off = track quantity only, never added to grocery list",
            )
            if st.form_submit_button("Save changes", width="stretch"):
                update_inventory_item(item_id, edited_name, edited_location, edited_min, edited_auto_grocery)
                st.rerun()

    st.space("small")

    # Delete
    if st.button(":material/delete: Delete item", key=f"delete_btn_{item_id}"):
        _confirm_delete(item_id, name)

    st.space("small")

    # QR code
    with st.expander(":material/qr_code: QR code", expanded=(focus == "qr")):
        qr = qrcode.make(str(item_id))
        buffer = io.BytesIO()
        qr.save(buffer, format="PNG")
        buffer.seek(0)
        st.image(buffer, width=200)
        st.caption(f"Scan to open: {name}")
