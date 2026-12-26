"""
admin_dashboard.py

"""

import html
import streamlit as st
from admin_users import render_user_management
from admin_students import render_student_management
from admin_reports import render_admin_reports


def render_admin_dashboard_cards(render_cards_fn):
    """Dashboard landing with welcome banner + nav cards."""
    name = st.session_state.get("full_name", st.session_state.get("username"))
    st.markdown(f"""
        <div class="welcome-banner">
            <h2>Welcome, {html.escape(str(name))}</h2>
            <p>What would you like to do today?</p>
        </div>
    """, unsafe_allow_html=True)

    render_cards_fn([
        ("👥", "User Management",     "User Management"),
        ("🎓", "Student Management",  "Student Management"),
        ("📋", "Reports",             "Reports"),
    ])


def render_admin_page(page, render_cards_fn):
    """Route admin to the correct page."""
    if page == "Dashboard":
        render_admin_dashboard_cards(render_cards_fn)
    elif page == "User Management":
        render_user_management()
    elif page == "Student Management":
        render_student_management()
    elif page == "Reports":
        render_admin_reports()
