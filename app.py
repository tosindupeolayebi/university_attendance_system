"""
app.py — SIBAS entry point. Cherry/Cream theme.
Handles: login, session, sidebar, CSS, routing.
Dashboard logic lives in separate modules. CSS lives in styles.css.

Run: streamlit run app.py
"""

from auth import authenticate_user
from admin_dashboard import render_admin_page
from lecturer_dashboard import render_lecturer_page
from student_dashboard import (
    render_student_dashboard_cards,
    render_student_profile,
    render_attendance_records,
)
import streamlit as st

st.set_page_config(page_title="SIBAS", page_icon="📝", layout="wide")


def inject_css():
    with open("styles.css") as f:
        css = f.read()
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------
def init_session():
    st.session_state.setdefault("logged_in", False)
    st.session_state.setdefault("user_id", None)
    st.session_state.setdefault("username", None)
    st.session_state.setdefault("email", None)
    st.session_state.setdefault("full_name", None)
    st.session_state.setdefault("role", None)
    st.session_state.setdefault("page", "Dashboard")
    st.session_state.setdefault("must_change_password", False)


def login_user(user_id, username, email, full_name, role, must_change_password):
    st.session_state["logged_in"] = True
    st.session_state["user_id"] = user_id
    st.session_state["username"] = username
    st.session_state["email"] = email
    st.session_state["full_name"] = full_name
    st.session_state["role"] = role
    st.session_state["page"] = "Dashboard"
    st.session_state["must_change_password"] = must_change_password


def logout_user():
    for key in (
        "logged_in",
        "user_id",
        "username",
        "email",
        "full_name",
        "role",
        "page",
        "must_change_password",
    ):
        st.session_state[key] = None
    st.session_state["logged_in"] = False
    st.session_state["must_change_password"] = False


def require_role(*allowed_roles):
    if not st.session_state.get("logged_in"):
        st.error("Please log in first.")
        st.stop()
    if st.session_state.get("role") not in allowed_roles:
        st.error("You do not have permission to view this page.")
        st.stop()


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------
def login_form():
    st.title("SIBAS — Login")
    st.caption("Student Attendance Management System")
    email = st.text_input("Email", placeholder="Enter your email address")
    password = st.text_input(
        "Password", type="password", placeholder="Enter your password"
    )
    if st.button("Log in"):
        if not email or not password:
            st.error("Please enter both email and password.")
        else:
            result = authenticate_user(email, password)
            if "error" in result:
                st.error(result["error"])
            else:
                login_user(
                    result["user_id"],
                    result["username"],
                    result["email"],
                    result["full_name"],
                    result["role"],
                    result["must_change_password"],
                )
                st.rerun()


# ---------------------------------------------------------------------------
# Force password change page
# ---------------------------------------------------------------------------
def render_force_password_change():
    from auth import update_user_password
    from db_connection import get_dict_conn

    st.markdown(
        """
        <div class="force-pw-box">
            <h2>🔐 Set Your Password</h2>
            <p>Your account was assigned a temporary password.
            Please choose a new password before continuing.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    new_password = st.text_input(
        "New Password",
        type="password",
        key="fp_new",
        placeholder="Enter your new password",
    )
    confirm_password = st.text_input(
        "Confirm New Password",
        type="password",
        key="fp_confirm",
        placeholder="Re-enter your new password",
    )

    if st.button("Set Password"):
        if len(new_password) < 6:
            st.error("Password must be at least 6 characters.")
        elif new_password != confirm_password:
            st.error("Passwords do not match.")
        else:
            try:
                uid = st.session_state["user_id"]
                update_user_password(uid, new_password)

                conn = get_dict_conn()
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE users SET must_change_password = FALSE WHERE user_id = %s",
                        (uid,),
                    )
                    conn.commit()
                conn.close()

                st.session_state["must_change_password"] = False
                st.success("Password updated! Redirecting to your dashboard...")
                st.rerun()
            except Exception as e:
                st.error(f"Error updating password: {e}")


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def render_sidebar():
    with st.sidebar:
        st.markdown(
            f"### {st.session_state.get('full_name', st.session_state.get('username'))}"
        )
        st.caption(
            f"@{st.session_state.get('username')} · {st.session_state.get('role')}"
        )
        st.divider()

        role = st.session_state.get("role")
        if role == "Administrator":
            nav_items = ["Dashboard", "User Management", "Student Management", "Reports"]
        elif role == "Lecturer":
            nav_items = ["Dashboard", "Create/Edit Session", "Upload Attendance"]
        elif role == "Student":
            nav_items = ["Dashboard", "View Profile", "Attendance Records"]
        else:
            nav_items = ["Dashboard"]

        current_page = st.session_state.get("page", "Dashboard")
        for item in nav_items:
            if item == current_page:
                st.markdown(
                    f"""<div style="background-color: rgba(255,252,246,0.15); color: #FFFCF6;
                    padding: 10px 16px; border-radius: 8px; font-weight: bold;
                    margin-bottom: 6px; border: 1.5px solid #FFFCF6;">{item}</div>""",
                    unsafe_allow_html=True,
                )
            else:
                if st.button(item, key=f"nav_{item}", use_container_width=True):
                    st.session_state["page"] = item
                    st.rerun()

        st.divider()
        if st.button("🚪 Log out", use_container_width=True):
            logout_user()
            st.rerun()


# ---------------------------------------------------------------------------
# Card helper (passed to dashboard modules)
# ---------------------------------------------------------------------------
def render_dashboard_cards(cards):
    cols = st.columns(len(cards))
    for i, (icon, label, target_page) in enumerate(cards):
        with cols[i]:
            if st.button(
                f"{icon}\n\n{label}",
                key=f"card_{target_page}",
                use_container_width=True,
                help=f"Go to {label}",
            ):
                st.session_state["page"] = target_page
                st.rerun()


# ---------------------------------------------------------------------------
# Main — routing only
# ---------------------------------------------------------------------------
def main():
    init_session()

    if not st.session_state.get("logged_in"):
        login_form()
        return

    # inject CSS first so ALL pages are styled correctly
    inject_css()

    # Intercept routing if user must change password
    if st.session_state.get("must_change_password"):
        render_force_password_change()
        return

    render_sidebar()

    role = st.session_state.get("role")
    page = st.session_state.get("page", "Dashboard")

    if role == "Administrator":
        require_role("Administrator")
        render_admin_page(page, render_dashboard_cards)

    elif role == "Lecturer":
        require_role("Lecturer")
        render_lecturer_page(page, render_dashboard_cards)

    elif role == "Student":
        require_role("Student")
        if page == "Dashboard":
            render_student_dashboard_cards(render_dashboard_cards)
        elif page == "View Profile":
            render_student_profile()
        elif page == "Attendance Records":
            render_attendance_records()

    else:
        st.error("Unknown role. Contact an administrator.")


if __name__ == "__main__":
    main()
