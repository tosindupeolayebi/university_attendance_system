"""
admin_users.py
--------------
SIBAS User Management Panel — clean card-row UI.
"""

import streamlit as st
from auth import (
    get_all_users,
    get_departments,
    create_user,
    update_user,
    update_user_password,
    set_user_active,
    delete_user,
    reset_user_password,
    DEFAULT_TEMP_PASSWORD,
)

# Students are registered via Student Management, not here
ROLES = ["Administrator", "Lecturer"]


def render_user_management():
    st.subheader("User Management")

    tab1, tab2 = st.tabs(["All Users", "Create New User"])

    with tab1:
        _render_user_table()

    with tab2:
        _render_create_user_form()


def _render_user_table():
    users = get_all_users()

    if not users:
        st.info("No users found in the system.")
        return

    st.caption(f"{len(users)} user(s) registered")

    search = (
        st.text_input(
            "🔍 Search users",
            placeholder="Search by username or email...",
            key="user_search",
        )
        .strip()
        .lower()
    )

    current_user_id = st.session_state.get("user_id")

    for user in users:
        if search:
            if (
                search not in user["username"].lower()
                and search not in user["email"].lower()
            ):
                continue

        uid = user["user_id"]
        active = user["is_active"]
        is_self = uid == current_user_id

        cols = st.columns([2.5, 3, 1.5, 1.5, 1.5, 1.5])

        with cols[0]:
            st.markdown(f"**{user['username']}**")
        with cols[1]:
            st.caption(user["email"])
        with cols[2]:
            st.caption(user["role"])
        with cols[3]:
            if is_self:
                st.caption("(you)")
            else:
                toggle_label = "Disable" if active else "Enable"
                if st.button(toggle_label, key=f"toggle_{uid}"):
                    set_user_active(uid, not active)
                    st.rerun()
        with cols[4]:
            if st.button("Edit", key=f"edit_{uid}"):
                for key in list(st.session_state.keys()):
                    if key.startswith("editing_"):
                        st.session_state.pop(key)
                st.session_state[f"editing_{uid}"] = True
        with cols[5]:
            if is_self:
                st.caption("(you)")
            else:
                if st.button("Delete", key=f"delete_{uid}"):
                    st.session_state[f"confirm_delete_{uid}"] = True

        if active:
            st.markdown(
                '<span style="background-color:#E3F5E1; color:#3D9A38; padding:3px 12px; '
                'border-radius:20px; font-size:12px; font-weight:bold;">Active</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span style="background-color:#FDEAEA; color:#E5484D; padding:3px 12px; '
                'border-radius:20px; font-size:12px; font-weight:bold;">Inactive</span>',
                unsafe_allow_html=True,
            )

        if st.session_state.get(f"editing_{uid}"):
            with st.expander(f"Editing: {user['username']}", expanded=True):
                _render_edit_form(user)

        if st.session_state.get(f"confirm_delete_{uid}"):
            st.warning(
                f"Are you sure you want to permanently delete **{user['username']}**? "
                "This cannot be undone."
            )
            yes_col, no_col = st.columns(2)
            with yes_col:
                if st.button("Yes, delete", key=f"yes_del_{uid}"):
                    delete_user(uid)
                    st.session_state.pop(f"confirm_delete_{uid}", None)
                    st.success(f"User {user['username']} deleted.")
                    st.rerun()
            with no_col:
                if st.button("Cancel", key=f"no_del_{uid}"):
                    st.session_state.pop(f"confirm_delete_{uid}", None)
                    st.rerun()

        st.divider()


def _render_edit_form(user):
    uid = user["user_id"]
    all_roles = ["Administrator", "Lecturer", "Student"]

    new_username = st.text_input(
        "Username",
        value=user["username"],
        key=f"uname_{uid}",
        placeholder="Enter username",
    )
    new_email = st.text_input(
        "Email",
        value=user["email"],
        key=f"email_{uid}",
        placeholder="Enter email address",
    )
    new_role = st.selectbox(
        "Role",
        all_roles,
        index=all_roles.index(user["role"]) if user["role"] in all_roles else 0,
        key=f"role_{uid}",
    )

    st.markdown("---")

    save_col, reset_col = st.columns(2)
    with save_col:
        save_clicked = st.button("Save Changes", key=f"save_{uid}")
    with reset_col:
        reset_clicked = st.button("Reset to Default Password", key=f"resetpwd_{uid}")

    st.caption(
        f"Reset password sets it to `{DEFAULT_TEMP_PASSWORD}` and forces "
        "the user to choose a new one on next login."
    )

    if save_clicked:
        if not new_username.strip():
            st.error("Username cannot be empty.")
        elif not new_email.strip():
            st.error("Email cannot be empty.")
        else:
            try:
                update_user(uid, new_username.strip(), new_email.strip(), new_role)
                st.success("User updated successfully.")
                st.session_state.pop(f"editing_{uid}", None)
                st.rerun()
            except Exception as e:
                st.error(f"Error updating user: {e}")

    if reset_clicked:
        try:
            reset_user_password(uid)
            st.success(
                "Password reset. They will be prompted to change it on next login."
            )
        except Exception as e:
            st.error(f"Error resetting password: {e}")


def _render_create_user_form():
    st.markdown("Create a new **Lecturer** or **Administrator** account.")
    st.info(
        f"Default password: **{DEFAULT_TEMP_PASSWORD}** — "
        "the user will be prompted to change it on first login."
    )
    st.caption("To register a student, use the Student Management page instead.")

    role = st.selectbox("Role", ROLES, key="new_role")

    full_name = st.text_input(
        "Full Name", key="new_full_name", placeholder="e.g. Azaria Grey"
    )
    username = st.text_input("Username", key="new_uname", placeholder="e.g. agrey")
    email = st.text_input("Email", key="new_email", placeholder="e.g. agrey@example.edu")

    # Extra fields for Lecturer only
    staff_number = None
    dept_id = None
    if role == "Lecturer":
        staff_number = st.text_input(
            "Staff Number", key="new_staff_no", placeholder="e.g. STAFF005"
        )
        depts = get_departments()
        if depts:
            dept_map = {name: did for did, name in depts}
            chosen_dept = st.selectbox(
                "Department", list(dept_map.keys()), key="new_dept"
            )
            dept_id = dept_map[chosen_dept]

    if st.button("Create User"):
        if not full_name.strip():
            st.error("Full name cannot be empty.")
            return
        if not username.strip():
            st.error("Username cannot be empty.")
            return
        if not email.strip():
            st.error("Email cannot be empty.")
            return
        if role == "Lecturer":
            if not staff_number or not staff_number.strip():
                st.error("Staff number is required for Lecturers.")
                return
            if not dept_id:
                st.error("Department is required for Lecturers.")
                return

        try:
            user_id = create_user(
                username=username.strip(),
                email=email.strip(),
                role=role,
                full_name=full_name.strip(),
                staff_number=staff_number.strip() if staff_number else None,
                dept_id=dept_id,
            )
            st.success(
                f"**{full_name}** created as **{role}** (ID: {user_id}). "
                f"They can log in with `{DEFAULT_TEMP_PASSWORD}` and will be "
                "prompted to set a new password."
            )
        except Exception as e:
            if "unique" in str(e).lower():
                st.error("That username, email, or staff number already exists.")
            else:
                st.error(f"Error creating user: {e}")
