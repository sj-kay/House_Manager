import calendar as cal_module
import json
from datetime import date, datetime, timedelta
from collections import defaultdict
from pathlib import Path

import streamlit as st

from database import (
    get_all_calendar_events,
    add_calendar_event,
    delete_calendar_event,
    upsert_google_calendar_event,
    update_calendar_event_google_id,
)

_MONTHS = ["January", "February", "March", "April", "May", "June",
           "July", "August", "September", "October", "November", "December"]

_CONFIG_FILE = Path(__file__).parent.parent / "gcal_config.json"


def _load_calendar_id():
    if _CONFIG_FILE.exists():
        return json.loads(_CONFIG_FILE.read_text()).get("calendar_id")
    return None


def _save_calendar_id(cal_id):
    _CONFIG_FILE.write_text(json.dumps({"calendar_id": cal_id}))


def _list_calendars():
    from gcal.google_auth import get_service
    result = get_service().calendarList().list().execute()
    return [(c["id"], c["summary"]) for c in result.get("items", [])]


@st.dialog("Delete event")
def _confirm_delete(event_id, title, google_event_id):
    st.write(f"Delete **{title}**? This cannot be undone.")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Delete", type="primary", key=f"cal_del_confirm_{event_id}", width="stretch"):
            if google_event_id:
                try:
                    from gcal.google_auth import get_service
                    cal_id = _load_calendar_id() or "primary"
                    get_service().events().delete(
                        calendarId=cal_id, eventId=google_event_id
                    ).execute()
                except Exception:
                    pass
            delete_calendar_event(event_id)
            st.session_state.pop("pending_delete_event", None)
            st.rerun()
    with col2:
        if st.button("Cancel", key=f"cal_del_cancel_{event_id}", width="stretch"):
            st.session_state.pop("pending_delete_event", None)
            st.rerun()


def _sync(cal_id):
    try:
        from gcal.google_auth import get_service
        service = get_service()

        now = datetime.utcnow()
        time_min = (now - timedelta(days=30)).isoformat() + "Z"
        time_max = (now + timedelta(days=180)).isoformat() + "Z"

        result = service.events().list(
            calendarId=cal_id,
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy="startTime",
        ).execute()

        for event in result.get("items", []):
            g_id = event["id"]
            title = event.get("summary", "(No title)")
            start = event["start"].get("date") or event["start"].get("dateTime", "")[:10]
            notes = event.get("description", "") or ""
            upsert_google_calendar_event(g_id, title, start, notes)

        for event in get_all_calendar_events():
            event_id, title, event_date, notes, g_id = event
            if not g_id:
                body = {
                    "summary": title,
                    "start": {"date": event_date},
                    "end": {"date": event_date},
                    "description": notes or "",
                }
                created = service.events().insert(calendarId=cal_id, body=body).execute()
                update_calendar_event_google_id(event_id, created["id"])

        return True, None
    except Exception as e:
        return False, str(e)


def _show_calendar_picker():
    st.subheader("Choose a calendar")
    st.caption("Select which Google Calendar to sync with this app.")
    try:
        calendars = _list_calendars()
    except Exception as e:
        st.error(f"Could not load calendars: {e}")
        return
    options = {name: cal_id for cal_id, name in calendars}
    choice = st.selectbox("Your calendars", list(options.keys()))
    if st.button("Use this calendar", use_container_width=True):
        _save_calendar_id(options[choice])
        st.session_state.pop("cal_show_picker", None)
        st.rerun()


def _build_calendar_html(year, month, events_by_date, today):
    cal = cal_module.Calendar(firstweekday=6)  # Sunday first
    weeks = cal.monthdayscalendar(year, month)

    html = """
    <style>
    .cal-table { width:100%; border-collapse:collapse; font-size:13px; table-layout:fixed; }
    .cal-table th { text-align:center; padding:6px 2px; font-weight:600;
                    color:#666; border-bottom:2px solid #ddd; }
    .cal-table td { vertical-align:top; padding:4px; border:1px solid #eee;
                    height:64px; overflow:hidden; }
    .cal-table td.cal-empty { background:#fafafa; }
    .cal-day { font-size:13px; font-weight:600; line-height:1.6; }
    .cal-today-num { display:inline-flex; align-items:center; justify-content:center;
                     background:#2196F3; color:#fff; border-radius:50%;
                     width:22px; height:22px; font-size:12px; font-weight:700; }
    .cal-event { display:block; font-size:10px; background:#D8EDCF;
                 border-radius:3px; padding:1px 3px; margin-top:2px;
                 white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    </style>
    <table class="cal-table">
    <tr>
    """
    for d in ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]:
        html += f"<th>{d}</th>"
    html += "</tr>"

    for week in weeks:
        html += "<tr>"
        for day in week:
            if day == 0:
                html += '<td class="cal-empty"></td>'
            else:
                date_str = f"{year}-{month:02d}-{day:02d}"
                is_today = date_str == today.isoformat()
                day_events = events_by_date.get(date_str, [])

                num = (f'<span class="cal-today-num">{day}</span>'
                       if is_today else
                       f'<span class="cal-day">{day}</span>')

                evts = "".join(
                    f'<span class="cal-event">{t[:14]}{"…" if len(t)>14 else ""}</span>'
                    for t in day_events[:3]
                )
                html += f"<td>{num}{evts}</td>"
        html += "</tr>"

    html += "</table>"
    return html


def _show_month_view(all_events, today):
    if "cal_view_year" not in st.session_state:
        st.session_state.cal_view_year = today.year
    if "cal_view_month" not in st.session_state:
        st.session_state.cal_view_month = today.month

    year = st.session_state.cal_view_year
    month = st.session_state.cal_view_month

    events_by_date = defaultdict(list)
    for event in all_events:
        events_by_date[event[2]].append(event[1])

    # Month navigation
    st.markdown(
        f"<div style='text-align:center;font-weight:700;font-size:17px;padding:4px 0'>"
        f"{_MONTHS[month-1]} {year}</div>",
        unsafe_allow_html=True,
    )
    col_prev, col_next = st.columns(2)
    with col_prev:
        if st.button("‹ Previous", key="cal_prev_month", use_container_width=True):
            if month == 1:
                st.session_state.cal_view_month = 12
                st.session_state.cal_view_year = year - 1
            else:
                st.session_state.cal_view_month -= 1
            st.rerun()
    with col_next:
        if st.button("Next ›", key="cal_next_month", use_container_width=True):
            if month == 12:
                st.session_state.cal_view_month = 1
                st.session_state.cal_view_year = year + 1
            else:
                st.session_state.cal_view_month += 1
            st.rerun()

    st.html(_build_calendar_html(year, month, events_by_date, today))


def show_calendar():
    st.title(":material/calendar_today: Calendar")

    today = date.today()
    cal_id = _load_calendar_id()

    if not cal_id or st.session_state.get("cal_show_picker"):
        _show_calendar_picker()
        return

    # ── Action bar ──────────────────────────────────────────────────
    col_toggle, col_actions = st.columns([1, 3], wrap=False)
    with col_toggle:
        view_mode = st.segmented_control(
            "View",
            options=[":material/list:", ":material/calendar_month:"],
            default=":material/calendar_month:",
            key="cal_view_mode",
            label_visibility="collapsed",
        )
    with col_actions:
        with st.container(horizontal=True):
            if st.button("+ Add event", key="cal_add_toggle"):
                st.session_state.cal_show_form = not st.session_state.get("cal_show_form", False)
            if st.button(":material/sync: Sync Google", key="cal_sync"):
                with st.spinner("Syncing…"):
                    ok, err = _sync(cal_id)
                if ok:
                    st.toast("Synced with Google Calendar")
                else:
                    st.toast(f"Sync failed: {err}", icon="⚠️")
                st.rerun()
            if st.button(":material/settings:", key="cal_settings", type="tertiary"):
                st.session_state.cal_show_picker = True
                st.rerun()

    # ── Add event form ───────────────────────────────────────────────
    if st.session_state.get("cal_show_form"):
        with st.form("cal_add_form", border=True):
            new_title = st.text_input("Title")
            col1, col2 = st.columns(2)
            with col1:
                new_date = st.date_input("Date", value=today, min_value=today)
            with col2:
                new_notes = st.text_input("Notes (optional)", value="")
            if st.form_submit_button("Add event", use_container_width=True):
                if new_title.strip():
                    new_id = add_calendar_event(
                        new_title.strip(), new_date.isoformat(), new_notes.strip() or None
                    )
                    try:
                        from gcal.google_auth import get_service
                        body = {
                            "summary": new_title.strip(),
                            "start": {"date": new_date.isoformat()},
                            "end": {"date": new_date.isoformat()},
                            "description": new_notes.strip(),
                        }
                        created = get_service().events().insert(
                            calendarId=cal_id, body=body
                        ).execute()
                        update_calendar_event_google_id(new_id, created["id"])
                    except Exception:
                        pass
                    st.session_state.cal_show_form = False
                    st.rerun()

    # ── Views ────────────────────────────────────────────────────────
    all_events = get_all_calendar_events()

    if view_mode == ":material/calendar_month:":
        _show_month_view(all_events, today)
    else:
        upcoming = [e for e in all_events if e[2] >= today.isoformat()]
        past = [e for e in all_events if e[2] < today.isoformat()]

        if not upcoming and not past:
            st.caption("No events yet. Add one or tap Sync Google.")
        else:
            by_month = defaultdict(list)
            for event in upcoming:
                by_month[event[2][:7]].append(event)

            for month_key in sorted(by_month.keys()):
                year, month = month_key.split("-")
                st.markdown(f"**{_MONTHS[int(month) - 1]} {year}**")
                for event in by_month[month_key]:
                    event_id, title, event_date, notes, g_id = event
                    d = date.fromisoformat(event_date)
                    try:
                        date_str = d.strftime("%a, %b %d").replace(" 0", " ")
                    except Exception:
                        date_str = event_date

                    is_today = event_date == today.isoformat()
                    label = f"{'🔵 ' if is_today else ''}{date_str} — **{title}**"
                    if notes:
                        label += f"  \n_{notes}_"

                    col1, col2 = st.columns([6, 1], wrap=False)
                    with col1:
                        st.markdown(label)
                    with col2:
                        if st.button(":material/delete:", key=f"cal_del_{event_id}", type="tertiary"):
                            st.session_state.pending_delete_event = (event_id, title, g_id)

            if past:
                st.space("small")
                with st.expander(f"Past events ({len(past)})"):
                    for event in reversed(past):
                        event_id, title, event_date, notes, g_id = event
                        col1, col2 = st.columns([6, 1], wrap=False)
                        with col1:
                            st.markdown(f"~~{event_date} — {title}~~")
                        with col2:
                            if st.button(":material/delete:", key=f"cal_del_p_{event_id}", type="tertiary"):
                                st.session_state.pending_delete_event = (event_id, title, g_id)

    if st.session_state.get("pending_delete_event"):
        _confirm_delete(*st.session_state.pending_delete_event)
