from datetime import datetime
import requests
import streamlit as st
from database import get_upcoming_events, get_grocery_items


WMO_CONDITIONS = {
    0:  ("Clear",         ":material/sunny:"),
    1:  ("Mostly clear",  ":material/sunny:"),
    2:  ("Partly cloudy", ":material/partly_cloudy_day:"),
    3:  ("Overcast",      ":material/cloud:"),
    45: ("Foggy",         ":material/foggy:"),
    48: ("Foggy",         ":material/foggy:"),
    51: ("Drizzle",       ":material/rainy:"),
    53: ("Drizzle",       ":material/rainy:"),
    55: ("Drizzle",       ":material/rainy:"),
    61: ("Rain",          ":material/rainy:"),
    63: ("Rain",          ":material/rainy:"),
    65: ("Heavy rain",    ":material/rainy:"),
    71: ("Snow",          ":material/cloudy_snowing:"),
    73: ("Snow",          ":material/cloudy_snowing:"),
    75: ("Heavy snow",    ":material/cloudy_snowing:"),
    80: ("Showers",       ":material/rainy:"),
    81: ("Showers",       ":material/rainy:"),
    82: ("Heavy showers", ":material/rainy:"),
    95: ("Thunderstorm",  ":material/thunderstorm:"),
    96: ("Thunderstorm",  ":material/thunderstorm:"),
    99: ("Thunderstorm",  ":material/thunderstorm:"),
}

ZIP_CODE = "45701"


@st.cache_data(ttl=86400)
def _get_coordinates(zip_code: str) -> tuple[float, float] | None:
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"postalcode": zip_code, "country": "US", "format": "json", "limit": 1},
            headers={"User-Agent": "HouseManagerApp/1.0"},
            timeout=5,
        )
        results = resp.json()
        if results:
            return float(results[0]["lat"]), float(results[0]["lon"])
    except Exception:
        pass
    return None


@st.cache_data(ttl=1800)
def _get_weather(lat: float, lon: float) -> dict | None:
    try:
        resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,weathercode",
                "temperature_unit": "fahrenheit",
                "forecast_days": 1,
            },
            timeout=5,
        )
        data = resp.json()
        current = data.get("current", {})
        code = int(current.get("weathercode", 0))
        condition, icon = WMO_CONDITIONS.get(code, ("Unknown", ":material/cloud:"))
        return {
            "temp": round(current.get("temperature_2m", 0)),
            "condition": condition,
            "icon": icon,
        }
    except Exception:
        return None


def show_home():
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good morning!"
    elif hour < 17:
        greeting = "Good afternoon!"
    else:
        greeting = "Good evening!"

    st.title(":material/home: House Manager")

    coords = _get_coordinates(ZIP_CODE)
    weather = _get_weather(*coords) if coords else None
    upcoming_count = len(get_upcoming_events(days=5))

    # Full-width weather bar
    st.html("""<style>
    .st-key-stat_weather { background-color: #F5F0C0 !important; }
    </style>""")
    with st.container(border=True, key="stat_weather"):
        if weather:
            st.markdown(
                f"{weather['icon']} **{weather['temp']}°F — {weather['condition']}** · Athens, OH",
                text_alignment="center",
            )
        else:
            st.markdown(":material/cloud: Athens, OH · unavailable", text_alignment="center")

    st.subheader(greeting)

    st.space("small")

    # Module tile grid
    st.html("""<style>
    .st-key-tile_card_inventory   { background-color: #D8EDCF !important; }
    .st-key-tile_card_grocery     { background-color: #F5E0C8 !important; }
    .st-key-tile_card_maintenance { background-color: #CCDCF0 !important; }
    .st-key-tile_card_garden      { background-color: #D8EDCF !important; }
    .st-key-tile_card_documents   { background-color: #F5E0C8 !important; }
    .st-key-tile_card_calendar    { background-color: #CCDCF0 !important; }
    .st-key-tile_card_inventory, .st-key-tile_card_grocery,
    .st-key-tile_card_maintenance, .st-key-tile_card_garden,
    .st-key-tile_card_documents,  .st-key-tile_card_calendar {
        position: relative;
        overflow: hidden;
    }
    .st-key-tile_inventory, .st-key-tile_grocery,
    .st-key-tile_maintenance, .st-key-tile_garden,
    .st-key-tile_documents, .st-key-tile_calendar {
        position: absolute !important;
        inset: 0 !important;
        z-index: 10;
    }
    .st-key-tile_inventory button, .st-key-tile_grocery button,
    .st-key-tile_maintenance button, .st-key-tile_garden button,
    .st-key-tile_documents button, .st-key-tile_calendar button {
        position: absolute !important;
        inset: 0 !important;
        background: transparent !important;
        border: none !important;
        color: transparent !important;
        cursor: pointer !important;
        min-width: unset !important;
    }
    </style>""")

    tiles = [
        ("inventory",   ":material/inventory_2:",    "Inventory",   "What's in the house?",  True),
        ("grocery",     ":material/shopping_cart:",  "Grocery",     "What do we need?",      True),
        ("maintenance", ":material/build:",          "Maintenance", "What needs attention?", True),
        ("garden",      ":material/yard:",           "Garden",      "What's growing?",        True),
        ("documents",   ":material/folder:",         "Documents",   "Receipts & manuals",     True),
        ("calendar",    ":material/calendar_today:", "Calendar",    "Reminders & events",     True),
    ]

    def _navigate(key):
        st.session_state.section = key
        if key == "inventory":
            st.session_state.inventory_action = "browse"
            st.session_state.pop("selected_inventory_item", None)

    def _navigate_calendar_list():
        st.session_state.section = "calendar"
        st.session_state.cal_view_mode = ":material/list:"

    for i in range(0, len(tiles), 2):
        row = tiles[i:i + 2]
        cols = st.columns(2, wrap=False)
        for col, (section_key, icon, label, caption_text, active) in zip(cols, row):
            with col:
                with st.container(border=True, key=f"tile_card_{section_key}"):
                    st.markdown(f"{icon} **{label}**", text_alignment="center")
                    st.caption(caption_text)
                    if active:
                        st.button(" ", type="tertiary", key=f"tile_{section_key}",
                                  width="stretch", on_click=_navigate, args=(section_key,))

    # Coming up
    st.space("small")
    st.subheader(":material/upcoming: Coming up")

    with st.container(border=True):
        col1, col2 = st.columns([5, 1], wrap=False)
        with col1:
            st.markdown(":material/calendar_today: **Upcoming Events**")
            st.caption(f"{upcoming_count} in the next 5 days")
        with col2:
            st.button(":material/chevron_right:", key="home_calendar_link", type="tertiary",
                      on_click=_navigate_calendar_list)

    grocery_items = get_grocery_items()
    grocery_count = sum(1 for item in grocery_items if not item[5])

    with st.container(border=True):
        col1, col2 = st.columns([5, 1], wrap=False)
        with col1:
            st.markdown(":material/shopping_cart: **Grocery list**")
            st.caption(f"{grocery_count} item{'s' if grocery_count != 1 else ''} to buy")
        with col2:
            st.button(":material/chevron_right:", key="home_grocery_link", type="tertiary",
                      on_click=_navigate, args=("grocery",))
