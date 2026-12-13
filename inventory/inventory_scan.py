from PIL import Image
from pyzbar.pyzbar import decode
import streamlit as st

from database import get_inventory_items


def show_inventory_scan():
    if st.button(":material/arrow_back: Back", key="scan_back"):
        st.session_state.inventory_action = "browse"
        st.rerun()

    st.subheader(":material/qr_code_scanner: Scan item")

    image = st.camera_input("Point the camera at a QR code")

    if image is not None:
        img = Image.open(image)
        decoded = decode(img)

        if decoded:
            qr_data = decoded[0].data.decode("utf-8")
            inventory_items = get_inventory_items()
            valid_ids = {str(item[0]) for item in inventory_items}

            if qr_data in valid_ids:
                st.session_state.selected_inventory_item = int(qr_data)
                st.rerun()
            else:
                st.error("QR code not recognized. Is this an inventory item?")
        else:
            st.warning("No QR code detected. Try again.")
