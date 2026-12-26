import pandas as pd
import streamlit as st
from db_connection import get_conn

VALID_STATUSES = {"Present", "Absent"}


def render_attendance_upload():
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

        st.subheader("Upload Attendance CSV")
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
            st.warning("You have no sessions yet. Create a session first.")
            return

        from collections import Counter
        combo_counts = Counter(
            (row[1], row[3].date()) for row in sessions
        )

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

        selected_session = st.selectbox("Select Session", list(session_options.keys()))
        sess_id = session_options[selected_session]

        st.markdown(
            "Upload a CSV with exactly **2 COLUMNS**: `matric_no` and `status`.  \n"
            "Status must be `Present` or `Absent` only."
        )

        uploaded_file = st.file_uploader("Choose CSV file", type=["csv"])

        if uploaded_file is not None:
            try:
                df = pd.read_csv(uploaded_file, dtype=str).fillna("")
                df.columns = [c.strip().lower() for c in df.columns]
                df = df.apply(
                    lambda col: col.map(
                        lambda x: x.strip() if isinstance(x, str) else x
                    )
                )
            except Exception as e:
                st.error(f"Could not read CSV: {e}")
                return

            # Check columns
            if list(df.columns) != ["matric_no", "status"]:
                st.error(
                    f"CSV must have exactly 2 columns: `matric_no` and `status`. "
                    f"Found: {list(df.columns)}"
                )
                return

            errors = []
            for idx, row in df.iterrows():
                row_num = idx + 2
                if row["status"] not in VALID_STATUSES:
                    errors.append(
                        f"Row {row_num}: invalid status '{row['status']}' "
                        f"for matric '{row['matric_no']}' — must be Present or Absent."
                    )

            if errors:
                st.error("CSV failed validation. Fix all issues before uploading:")
                st.code("\n".join(errors), language=None)
                return

            st.dataframe(df, use_container_width=True)

            if st.button("Confirm Upload"):

                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT 1 FROM attendance_sessions
                        WHERE sess_id = %s AND lecturer_id = %s
                        """,
                        (sess_id, lecturer_id),
                    )
                    owns_session = cur.fetchone()

                if not owns_session:
                    st.error(
                        "You do not have permission to upload attendance for this session."
                    )
                    return

                inserted, skipped = 0, 0
                skip_messages = []

                try:
                    with conn.cursor() as cur:
                        for idx, row in df.iterrows():
                            row_num = idx + 2
                            matric_no = row["matric_no"]
                            status = row["status"]

                            cur.execute(
                                "SELECT student_id FROM students WHERE matric_no = %s",
                                (matric_no,),
                            )
                            student = cur.fetchone()

                            if not student:
                                skip_messages.append(
                                    f"Row {row_num}: matric '{matric_no}' not found — skipped."
                                )
                                skipped += 1
                                continue

                            student_id = student[0]


                            cur.execute(
                                """
                                SELECT 1 FROM course_enrollment ce
                                JOIN attendance_sessions s ON s.course_id = ce.course_id
                                WHERE ce.student_id = %s AND s.sess_id = %s
                                """,
                                (student_id, sess_id),
                            )

                            if not cur.fetchone():
                                skip_messages.append(
                                    f"Row {row_num}: matric '{matric_no}' is not enrolled "
                                    f"in the course for this session — skipped."
                                )
                                skipped += 1
                                continue

                            cur.execute(
                                """
                                INSERT INTO attendance_records (sess_id, student_id, status)
                                VALUES (%s, %s, %s)
                                ON CONFLICT (sess_id, student_id)
                                DO UPDATE SET status = EXCLUDED.status
                                """,
                                (sess_id, student_id, status),
                            )
                            inserted += 1

                    conn.commit()
                    st.success(
                        f"Upload complete — {inserted} record(s) saved, "
                        f"{skipped} skipped."
                    )

                    if skip_messages:
                        with st.expander("Skipped rows"):
                            st.code("\n".join(skip_messages), language=None)

                except Exception as e:
                    conn.rollback()
                    st.error(f"Upload failed and was rolled back: {e}")

    finally:
        conn.close()
