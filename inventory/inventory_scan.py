from PIL import Image
from pyzbar.pyzbar import decode
import streamlit as st

from database import get_inventory_items


def show_inventory_scan():

    st.subheader("📷 Scan Item")

    # Camera input captures a photo. On phones this opens the camera directly.
    # On a laptop it uses the webcam.
    image = st.camera_input("Point the camera at a QR code")

    if image is not None:

        # Convert the captured image to a format pyzbar can read.
        img = Image.open(image)
        decoded = decode(img)

        if decoded:

            # pyzbar returns a list of decoded objects. Take the first one
            # and extract the text data, which should be the item id.
            qr_data = decoded[0].data.decode("utf-8")

            # Look up the item id in the database to make sure it exists.
            inventory_items = get_inventory_items()
            valid_ids = {str(item[0]) for item in inventory_items}

            if qr_data in valid_ids:
                # Valid item found — route to the item detail screen.
                st.session_state.selected_inventory_item = int(qr_data)
                st.rerun()

            else:
                st.error("QR code not recognized. Is this an inventory item?")

        else:
            st.warning("No QR code detected. Try again.")
