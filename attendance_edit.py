import streamlit as st
from db_connection import get_conn
from collections import Counter


def render_attendance_edit():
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

        st.subheader("Edit Attendance Records")

        # Fetch only this lecturer's sessions
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT s.sess_id, s.sess_title, c.course_code, s.sess_date, s.created_at
                FROM attendance_sessions s
                JOIN courses c ON s.course_id = c.course_id
                WHERE s.lecturer_id = %s
                ORDER BY s.sess_date DESC, s.created_at ASC
                """,
                (lecturer_id,),
            )
            sessions = cur.fetchall()

        if not sessions:
            st.info("You have no sessions yet. Create a session first.")
            return

        combo_counts = Counter((row[1], row[3].date()) for row in sessions)
        session_options = {}
        for row in sessions:
            sess_id, title, course_code, sess_date, created_at = (
                row[0], row[1], row[2], row[3], row[4]
            )
            date_str = sess_date.strftime("%Y-%m-%d")
            combo_key = (title, sess_date.date())

            if combo_counts[combo_key] > 1:
                time_str = created_at.strftime("%I:%M %p")
                label = f"{course_code} — {title} ({date_str}, created {time_str})"
            else:
                label = f"{course_code} — {title} ({date_str})"

            session_options[label] = sess_id

        selected_label = st.selectbox("Select Session", list(session_options.keys()))
        sess_id = session_options[selected_label]

        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM attendance_sessions WHERE sess_id = %s AND lecturer_id = %s",
                (sess_id, lecturer_id),
            )
            if not cur.fetchone():
                st.error("You do not have permission to edit this session.")
                return

        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT ar.record_id, s.matric_no, s.full_name, ar.status
                FROM attendance_records ar
                JOIN students s ON ar.student_id = s.student_id
                WHERE ar.sess_id = %s
                ORDER BY s.matric_no
                """,
                (sess_id,),
            )
            records = cur.fetchall()

        if not records:
            st.info("No attendance records for this session yet. Upload a CSV first.")
            return

        st.caption(f"{len(records)} student(s) in this session")
        st.markdown("---")


        for record in records:
            record_id, matric_no, full_name, current_status = record

            col1, col2, col3 = st.columns([3, 2, 1.5])

            with col1:
                st.markdown(f"**{full_name}**")
                st.caption(matric_no)

            with col2:
                new_status = st.selectbox(
                    "Status",
                    ["Present", "Absent"],
                    index=0 if current_status == "Present" else 1,
                    key=f"status_{record_id}",
                    label_visibility="collapsed",
                )

            with col3:
                if st.button("Save", key=f"save_{record_id}"):
                    if new_status == current_status:
                        st.info("No change.")
                    else:
                        try:
                            with conn.cursor() as cur:
                                cur.execute(
                                    """
                                    UPDATE attendance_records
                                    SET status = %s
                                    WHERE record_id = %s
                                    """,
                                    (new_status, record_id),
                                )
                                conn.commit()
                            st.success(f"Updated to {new_status}.")
                        except Exception as e:
                            conn.rollback()
                            st.error(f"Failed to update: {e}")

            st.divider()

    finally:
        conn.close()
