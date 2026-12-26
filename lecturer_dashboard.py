"""
lecturer_dashboard.py
"""

import html
import streamlit as st
from lecturer_attendance import render_create_session
from attendance_upload import render_attendance_upload
from attendance_edit import render_attendance_edit


def render_lecturer_dashboard_cards(render_cards_fn):
    """Dashboard landing with welcome banner + nav cards."""
    name = st.session_state.get("full_name", st.session_state.get("username"))
    st.markdown(
        f"""
        <div class="welcome-banner">
            <h2>Welcome, {html.escape(str(name))}</h2>
            <p>What would you like to do today?</p>
        </div>
    """,
        unsafe_allow_html=True,
    )

    render_cards_fn(
        [
            ("📋", "Create / Edit Session", "Create/Edit Session"),
            ("📤", "Upload Attendance", "Upload Attendance"),
        ]
    )


def render_lecturer_page(page, render_cards_fn):
    """Route lecturer to the correct page."""
    if page == "Dashboard":
        render_lecturer_dashboard_cards(render_cards_fn)

    elif page == "Create/Edit Session":
        st.header("Session Management")
        tab1, tab2 = st.tabs(["Create Session", "Edit Attendance"])
        with tab1:
            render_create_session()
        with tab2:
            render_attendance_edit()

    elif page == "Upload Attendance":
        st.header("Upload Attendance")
        render_attendance_upload()
