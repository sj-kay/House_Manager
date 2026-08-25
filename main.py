import streamlit as st
from database import (
    create_tables
)
from inventory.inventory import show_inventory

create_tables()

st.title("🏠 Our House Inventory")

show_inventory()

