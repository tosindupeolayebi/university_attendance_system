import streamlit as st
from db_connection import get_conn


def render_create_session():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT lecturer_id FROM lecturers WHERE user_id = %s",
                (st.session_state["user_id"],),
            )
            lecturer = cur.fetchone()

        if not lecturer:
            st.error("No lecturer account found for this user.")
            return

        lecturer_id = lecturer[0]

        st.subheader("Create Attendance Session")

        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT course_id, course_code, course_title
                FROM courses
                WHERE lecturer_id = %s
                ORDER BY course_code
                """,
                (lecturer_id,),
            )
            courses = cur.fetchall()

        if not courses:
            st.warning("You have no courses assigned to you.")
            return

        course_options = {f"{row[1]} — {row[2]}": row[0] for row in courses}

        with st.form("create_session_form"):
            selected_course = st.selectbox("Select Course", list(course_options.keys()))
            session_date = st.date_input("Session Date")
            session_title = st.text_input(
                "Session Title", placeholder="e.g. Week 1: Introduction"
            )
            submitted = st.form_submit_button("Create Session")

            if submitted:
                from datetime import date

                if not session_title.strip():
                    st.error("Session title cannot be empty.")
                elif session_date > date.today():
                    st.error(
                        "Session date cannot be in the future. You can only record attendance for classes that have already taken place."
                    )
                else:
                    course_id = course_options[selected_course]
                    try:
                        with conn.cursor() as cur:
                            cur.execute(
                                """
                                INSERT INTO attendance_sessions
                                    (course_id, lecturer_id, sess_date, sess_title)
                                VALUES (%s, %s, %s, %s)
                                """,
                                (
                                    course_id,
                                    lecturer_id,
                                    session_date,
                                    session_title.strip(),
                                ),
                            )
                            conn.commit()
                        st.success(
                            f"Session '{session_title.strip()}' created successfully!"
                        )
                    except Exception as e:
                        conn.rollback()
                        st.error(f"Failed to create session: {e}")

    finally:
        conn.close()
