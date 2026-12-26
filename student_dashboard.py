"""
student_dashboard.py

"""

import html
import streamlit as st
from db_connection import get_conn, get_dict_conn
from student_stats_view import render_attendance_stats


def render_student_dashboard_cards(render_cards_fn):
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
            ("👤", "View Profile",       "View Profile"),
            ("📋", "Attendance Records", "Attendance Records"),
        ]
    )


def render_student_profile():
    user_id = st.session_state.get("user_id")

    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT s.student_id, s.full_name, s.email, s.matric_no,
                       s.level_of_study, d.dept_name AS department,
                       p.prog_name AS programme, u.username, u.is_active
                FROM students s
                JOIN departments d ON s.dept_id = d.dept_id
                JOIN programmes p  ON s.prog_id = p.prog_id
                JOIN users u       ON u.user_id  = s.user_id
                WHERE s.user_id = %s
                """,
                (user_id,),
            )
            student = cur.fetchone()
    finally:
        conn.close()

    if not student:
        st.warning("Student profile not found. Contact an administrator.")
        return

    initials = "".join([w[0] for w in student["full_name"].split()[:2]]).upper()

    st.markdown(
        f"""
        <div style="text-align: center; margin-bottom: 24px;">
            <div style="width: 90px; height: 90px; border-radius: 50%;
                 background-color: #4D0909; color: #FFFCF6; font-size: 32px;
                 font-weight: bold; display: flex; align-items: center;
                 justify-content: center; margin: 0 auto 8px auto;">
                {initials}
            </div>
            <div style="color: #888; font-size: 13px;">
                {"Account active" if student["is_active"] else "Account inactive"}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        st.caption("Full Name")
        st.markdown(f"**{student['full_name']}**")

        st.caption("Email")
        st.markdown(f"**{student['email']}**")

        st.caption("Matric Number")
        st.markdown(f"**{student['matric_no']}**")

        st.caption("Username")
        st.markdown(f"**{student['username']}**")

    with col2:
        st.caption("Department")
        st.markdown(f"**{student['department']}**")

        st.caption("Programme")
        st.markdown(f"**{student['programme']}**")

        st.caption("Level of Study")
        st.markdown(f"**{student['level_of_study']}**")

        st.caption("Account Status")
        st.markdown(f"**{'Active' if student['is_active'] else 'Inactive'}**")

    # Enrolled courses
    st.divider()
    st.subheader("Enrolled Courses")

    conn2 = get_conn()
    try:
        with conn2.cursor() as cur:
            cur.execute(
                """
                SELECT c.course_code, c.course_title,
                       d.dept_name AS department,
                       l.full_name AS lecturer
                FROM course_enrollment ce
                JOIN courses c      ON ce.course_id  = c.course_id
                JOIN departments d  ON c.dept_id     = d.dept_id
                JOIN lecturers l    ON c.lecturer_id = l.lecturer_id
                WHERE ce.student_id = %s
                ORDER BY c.course_code
                """,
                (student["student_id"],),
            )
            courses = cur.fetchall()
    finally:
        conn2.close()

    if not courses:
        st.info("You are not enrolled in any courses yet.")
    else:
        st.table(
            [
                {
                    "Course Code": code,
                    "Course Title": title,
                    "Department": dept,
                    "Lecturer": lecturer,
                }
                for code, title, dept, lecturer in courses
            ]
        )


def render_attendance_records():
    st.header("Attendance Records")
    render_attendance_stats()
