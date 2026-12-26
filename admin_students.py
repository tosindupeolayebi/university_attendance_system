"""
admin_students.py

"""

import re

import pandas as pd
import streamlit as st

from db_connection import get_conn
from hash_password import hash_password

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
EXPECTED_CSV_COLUMNS = [
    "matric_no",
    "full_name",
    "email",
    "department",
    "programme",
    "level",
    "course_codes",
]

LEVEL_OPTIONS = ["100", "200", "300", "400", "500", "PG"]

DEFAULT_STUDENT_PASSWORD = "Student@1234"

MATRIC_NO_REGEX = re.compile(r"^\d{11}$")
ALLOWED_EMAIL_DOMAIN = "@example.edu"



def is_valid_matric_no(matric_no):
    """Matric number must be exactly 11 digits, numbers only."""
    return bool(MATRIC_NO_REGEX.fullmatch(str(matric_no).strip()))


def is_valid_email(email):
    """Email must belong to the @example.edu domain (case-insensitive)."""
    return str(email).strip().lower().endswith(ALLOWED_EMAIL_DOMAIN)


# ---------------------------------------------------------------------------
# Level / course-code helpers
# ---------------------------------------------------------------------------
def get_course_level(course_code):
    digits = "".join(ch for ch in str(course_code) if ch.isdigit())
    if not digits:
        return None
    return int(digits[0]) * 100


def course_allowed_for_level(course_code, student_level):

    if str(student_level).strip().upper() == "PG":
        return True

    course_lvl = get_course_level(course_code)
    if course_lvl is None:
        return True

    try:
        student_lvl = int(str(student_level).strip())
    except (TypeError, ValueError):
        return True

    return course_lvl == student_lvl


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------
def fetch_departments():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT dept_id, dept_name FROM departments ORDER BY dept_name;")
        return cur.fetchall()


def fetch_programmes(dept_id=None):
    with get_conn() as conn, conn.cursor() as cur:
        if dept_id is None:
            cur.execute(
                "SELECT prog_id, prog_name, dept_id FROM programmes ORDER BY prog_name;"
            )
        else:
            cur.execute(
                "SELECT prog_id, prog_name, dept_id FROM programmes WHERE dept_id = %s ORDER BY prog_name;",
                (dept_id,),
            )
        return cur.fetchall()


def fetch_courses():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT course_id, course_code, course_title FROM courses ORDER BY course_code;"
        )
        return cur.fetchall()


def fetch_students_df():
    sql = """
        SELECT s.student_id,
               s.matric_no,
               s.full_name,
               s.email,
               s.level_of_study   AS level,
               d.dept_name        AS department,
               p.prog_name        AS programme,
               u.username,
               u.is_active
        FROM students s
        JOIN departments d ON s.dept_id = d.dept_id
        JOIN programmes  p ON s.prog_id = p.prog_id
        JOIN users       u ON s.user_id = u.user_id
        ORDER BY s.matric_no;
    """
    with get_conn() as conn:
        return pd.read_sql_query(sql, conn)


def fetch_student_by_id(student_id):
    sql = """
        SELECT s.student_id, s.matric_no, s.full_name, s.email,
               s.level_of_study, s.dept_id, s.prog_id, s.user_id,
               u.username, u.is_active
        FROM students s
        JOIN users u ON s.user_id = u.user_id
        WHERE s.student_id = %s;
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (student_id,))
        return cur.fetchone()


def insert_student(
    matric_no,
    full_name,
    email,
    level,
    dept_id,
    prog_id,
    course_ids,
    username=None,
    password=None,
):
    if not is_valid_matric_no(matric_no):
        raise ValueError("Matric number must be exactly 11 digits (numbers only).")
    if not is_valid_email(email):
        raise ValueError(f"Email must be a valid {ALLOWED_EMAIL_DOMAIN} address.")
    if not course_ids:
        raise ValueError("A student must be enrolled in at least one course.")

    if not username:
        parts = full_name.strip().lower().split()
        if len(parts) >= 2:
            username = parts[0] + parts[-1]
        else:
            username = parts[0] if parts else matric_no.lower()
        # Remove any spaces or special characters
        username = "".join(c for c in username if c.isalnum())
    if not password:
        password = DEFAULT_STUDENT_PASSWORD
    pw_hash = hash_password(password)

    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (username, email, password_hash, role, is_active, must_change_password)
                VALUES (%s, %s, %s, 'Student', TRUE, TRUE) RETURNING user_id;
                """,
                (username, email, pw_hash),
            )
            user_id = cur.fetchone()[0]

            cur.execute(
                """
                INSERT INTO students
                (matric_no, full_name, email, level_of_study, dept_id, prog_id, user_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING student_id;
                """,
                (matric_no, full_name, email, str(level), dept_id, prog_id, user_id),
            )
            student_id = cur.fetchone()[0]

            for cid in course_ids or []:
                # Re-check the course's level against the student's level here,
                # inside the transaction, so a stale/bypassed UI can never
                # actually get a mismatched-level course written to the database.
                cur.execute(
                    "SELECT course_code FROM courses WHERE course_id = %s;", (cid,)
                )
                crow = cur.fetchone()
                if crow and not course_allowed_for_level(crow[0], level):
                    raise ValueError(
                        f"Course '{crow[0]}' does not match this student's level "
                        f"({level}) and cannot be assigned."
                    )
                cur.execute(
                    """
                    INSERT INTO course_enrollment (student_id, course_id)
                    VALUES (%s, %s)
                    ON CONFLICT (student_id, course_id) DO NOTHING;
                    """,
                    (student_id, cid),
                )
        conn.commit()
        return student_id, username
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_student(student_id, full_name, email, level, dept_id, prog_id):
    if not is_valid_email(email):
        raise ValueError(f"Email must be a valid {ALLOWED_EMAIL_DOMAIN} address.")
    sql = (
        "UPDATE students SET full_name=%s, email=%s, level_of_study=%s, "
        "dept_id=%s, prog_id=%s WHERE student_id=%s;"
    )
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (full_name, email, str(level), dept_id, prog_id, student_id))
        conn.commit()


def delete_student(student_id):
    """Delete student + cascade their user account."""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT user_id FROM students WHERE student_id=%s;", (student_id,))
        row = cur.fetchone()
        if not row:
            return False
        user_id = row[0]
        cur.execute("DELETE FROM students WHERE student_id=%s;", (student_id,))
        cur.execute("DELETE FROM users WHERE user_id=%s;", (user_id,))
        conn.commit()
        return True


# ---------------------------------------------------------------------------
# CSV validation & bulk insert
# ---------------------------------------------------------------------------
def read_csv_safely(file_or_path):
    df = pd.read_csv(file_or_path, dtype=str, keep_default_na=False)
    df = df.apply(lambda c: c.str.strip() if c.dtype == "object" else c)
    df = df.where(df != "")
    required = ["matric_no", "full_name", "email"]
    present = [c for c in required if c in df.columns]
    if present:
        df = df.dropna(how="all", subset=present).reset_index(drop=True)
    return df


def validate_csv(df):
    errors = []
    missing = [c for c in EXPECTED_CSV_COLUMNS if c not in df.columns]
    if missing:
        errors.append("Missing required columns: " + ", ".join(missing))
        return False, errors

    if df.empty:
        errors.append("CSV is empty.")
        return False, errors

    for idx, row in df.iterrows():
        row_num = idx + 2
        for col in [
            "matric_no",
            "full_name",
            "email",
            "department",
            "programme",
            "level",
        ]:
            val = row[col]
            if pd.isna(val) or str(val).strip() == "":
                errors.append(f"Row {row_num}: '{col}' is empty.")

        matric_val = row["matric_no"]
        if not pd.isna(matric_val) and str(matric_val).strip():
            if not is_valid_matric_no(matric_val):
                errors.append(
                    f"Row {row_num}: matric_no '{matric_val}' must be exactly "
                    "11 digits (numbers only)."
                )

        email_val = row["email"]
        if not pd.isna(email_val) and str(email_val).strip():
            if not is_valid_email(email_val):
                errors.append(
                    f"Row {row_num}: email '{email_val}' must be a valid "
                    f"{ALLOWED_EMAIL_DOMAIN} address."
                )

        cc_check = row.get("course_codes")
        if pd.isna(cc_check) or str(cc_check).strip() == "":
            errors.append(
                f"Row {row_num}: 'course_codes' is empty -- every student must "
                "be enrolled in at least one course."
            )

        lvl = row["level"]
        if not pd.isna(lvl) and str(lvl).strip() not in LEVEL_OPTIONS:
            errors.append(
                f"Row {row_num}: level '{lvl}' is not one of {', '.join(LEVEL_OPTIONS)}."
            )

        if not pd.isna(lvl) and str(lvl).strip() in LEVEL_OPTIONS:
            cc_raw = row.get("course_codes")
            course_codes_raw = "" if pd.isna(cc_raw) else str(cc_raw).strip()
            if course_codes_raw:
                codes = [c.strip() for c in course_codes_raw.split("|") if c.strip()]
                for code in codes:
                    if not course_allowed_for_level(code, str(lvl).strip()):
                        errors.append(
                            f"Row {row_num}: course '{code}' does not match the "
                            f"student's level ({str(lvl).strip()}) and cannot be assigned."
                        )
    return (len(errors) == 0), errors


def bulk_insert_csv(df):
    depts = {r[1]: r[0] for r in fetch_departments()}
    progs = {r[1]: r[0] for r in fetch_programmes()}
    course_lookup = {r[1]: r[0] for r in fetch_courses()}

    inserted, skipped = 0, 0
    messages = []

    conn = get_conn()
    try:
        with conn.cursor() as cur:
            for idx, row in df.iterrows():
                row_num = idx + 2
                matric_no = str(row["matric_no"]).strip()
                full_name = str(row["full_name"]).strip()
                email = str(row["email"]).strip()
                dept_name = str(row["department"]).strip()
                prog_name = str(row["programme"]).strip()
                level = str(row["level"]).strip()
                cc_raw = row.get("course_codes")
                course_codes_raw = "" if pd.isna(cc_raw) else str(cc_raw).strip()

                if dept_name not in depts:
                    raise ValueError(
                        f"Row {row_num}: department '{dept_name}' not found in database."
                    )
                if prog_name not in progs:
                    raise ValueError(
                        f"Row {row_num}: programme '{prog_name}' not found in database."
                    )
                if not is_valid_matric_no(matric_no):
                    raise ValueError(
                        f"Row {row_num}: matric_no '{matric_no}' must be exactly "
                        "11 digits."
                    )
                if not is_valid_email(email):
                    raise ValueError(
                        f"Row {row_num}: email '{email}' must be a valid "
                        f"{ALLOWED_EMAIL_DOMAIN} address."
                    )
                if not course_codes_raw:
                    raise ValueError(
                        f"Row {row_num}: 'course_codes' is empty -- every "
                        "student must be enrolled in at least one course."
                    )

                cur.execute("SELECT 1 FROM students WHERE matric_no=%s;", (matric_no,))
                if cur.fetchone():
                    messages.append(
                        f"Row {row_num}: matric '{matric_no}' already exists -- skipped."
                    )
                    skipped += 1
                    continue

                parts = full_name.strip().lower().split()
                if len(parts) >= 2:
                    username = parts[0] + parts[-1]
                else:
                    username = parts[0] if parts else matric_no.lower()
                    username = "".join(c for c in username if c.isalnum())

                cur.execute("SELECT 1 FROM users WHERE username=%s;", (username,))
                if cur.fetchone():
                    messages.append(
                        f"Row {row_num}: username '{username}' already exists -- skipped."
                    )
                    skipped += 1
                    continue

                pw_hash = hash_password(DEFAULT_STUDENT_PASSWORD)

                cur.execute(
                    """
                    INSERT INTO users (username, email, password_hash, role, is_active, must_change_password)
                    VALUES (%s, %s, %s, 'Student', TRUE, TRUE) RETURNING user_id;
                    """,
                    (username, email, pw_hash),
                )
                user_id = cur.fetchone()[0]

                cur.execute(
                    """
                    INSERT INTO students
                    (matric_no, full_name, email, level_of_study, dept_id, prog_id, user_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING student_id;
                    """,
                    (
                        matric_no,
                        full_name,
                        email,
                        level,
                        depts[dept_name],
                        progs[prog_name],
                        user_id,
                    ),
                )
                student_id = cur.fetchone()[0]

                if course_codes_raw:
                    codes = [
                        c.strip() for c in course_codes_raw.split("|") if c.strip()
                    ]
                    for code in codes:
                        cid = course_lookup.get(code)
                        if cid is None:
                            messages.append(
                                f"Row {row_num}: course code '{code}' not found -- enrolment skipped."
                            )
                            continue

                        if not course_allowed_for_level(code, level):
                            messages.append(
                                f"Row {row_num}: course '{code}' does not match "
                                f"student level {level} -- enrolment skipped."
                            )
                            continue
                        cur.execute(
                            """
                            INSERT INTO course_enrollment (student_id, course_id)
                            VALUES (%s, %s)
                            ON CONFLICT (student_id, course_id) DO NOTHING;
                            """,
                            (student_id, cid),
                        )

                inserted += 1
        conn.commit()
    except Exception as e:
        conn.rollback()
        messages.append("BATCH ROLLED BACK -- " + str(e))
        return {
            "inserted": 0,
            "skipped": 0,
            "failed": len(df),
            "messages": messages,
            "rolled_back": True,
        }
    finally:
        conn.close()

    return {
        "inserted": inserted,
        "skipped": skipped,
        "failed": 0,
        "messages": messages,
        "rolled_back": False,
    }


def fetch_courses_by_dept(dept_id):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT course_id, course_code, course_title "
            "FROM courses WHERE dept_id = %s ORDER BY course_code;",
            (dept_id,),
        )
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------------------------
def render_student_management():
    st.title("Student Management")
    st.caption("Administrator panel -- add, import, view and edit students.")

    tab_add, tab_bulk, tab_list = st.tabs(
        ["Add Student", "Bulk Upload (CSV)", "View / Edit / Delete"]
    )

    with tab_add:
        st.subheader("Register a single student")
        st.info(
            f"Student's default password will be **{DEFAULT_STUDENT_PASSWORD}**. "
            "They will be prompted to set a new password on first login."
        )

        depts = fetch_departments()
        if not depts:
            st.warning("No departments in the database.")
            return

        dept_label = {name: did for did, name in depts}
        chosen_dept_name = st.selectbox("Department", list(dept_label.keys()))
        dept_id = dept_label[chosen_dept_name]

        progs = fetch_programmes(dept_id)
        prog_id = None
        if not progs:
            st.warning("No programmes for this department.")
        else:
            prog_label = {name: pid for pid, name, _ in progs}
            chosen_prog_name = st.selectbox("Programme", list(prog_label.keys()))
            prog_id = prog_label[chosen_prog_name]

        level = st.selectbox(
            "Level of study*", LEVEL_OPTIONS, index=2, key="add_student_level"
        )

        with st.form("add_student_form", clear_on_submit=True):
            matric_no = st.text_input(
                "Matric number* (11 digits)", placeholder="24110000999"
            )
            full_name = st.text_input("Full name*", placeholder="e.g. John Doe")
            email = st.text_input(
                "Email* (must be @example.edu)", placeholder="e.g. jdoe@example.edu"
            )

            courses = fetch_courses_by_dept(dept_id)
            course_label = {
                (code + " -- " + title): cid
                for cid, code, title in courses
                if course_allowed_for_level(code, level)
            }
            if courses and not course_label:
                st.caption(
                    f"No level {level} courses are available in this "
                    "department yet."
                )
            picked_courses = st.multiselect(
                f"Enrol in courses* (at least one required). Only level "
                f"{level} courses are shown.",
                list(course_label.keys()),
            )
            picked_course_ids = [course_label[c] for c in picked_courses]

            submitted = st.form_submit_button("Create student")

            if submitted:
                field_errors = []
                if not (matric_no and full_name and email and prog_id):
                    field_errors.append("Please complete all required fields.")
                if matric_no and not is_valid_matric_no(matric_no):
                    field_errors.append(
                        "Matric number must be exactly 11 digits (numbers only)."
                    )
                if email and not is_valid_email(email):
                    field_errors.append(
                        f"Email must be a valid {ALLOWED_EMAIL_DOMAIN} address."
                    )
                if not picked_course_ids:
                    field_errors.append(
                        "Please assign at least one course -- enrolment is required."
                    )

                if field_errors:
                    for fe in field_errors:
                        st.error(fe)
                else:
                    try:
                        sid, uname = insert_student(
                            matric_no=matric_no.strip(),
                            full_name=full_name.strip(),
                            email=email.strip(),
                            level=level,
                            dept_id=dept_id,
                            prog_id=prog_id,
                            course_ids=picked_course_ids,
                        )
                        st.success(
                            f"Student created! Username: **{uname}** — "
                            f"temp password: **{DEFAULT_STUDENT_PASSWORD}**. "
                            "They will be asked to change it on first login."
                        )
                    except Exception as e:
                        st.error("Could not create student: " + str(e))

    # ---- Bulk CSV upload ----
    with tab_bulk:
        st.subheader("Bulk upload students from CSV")
        st.markdown(
            "**Required columns** (header row must match exactly):  \n"
            "`" + ", ".join(EXPECTED_CSV_COLUMNS) + "`  \n"
            "`course_codes` is pipe-separated, e.g. `CSC301|CSC323`, and is "
            "**required** -- every student must be enrolled in at least one "
            "course. A course's level must match the student's own level "
            "exactly (e.g. a 400-level course for a 200-level student will "
            "fail validation)."
        )
        st.info(
            f"All uploaded students will use **{DEFAULT_STUDENT_PASSWORD}** as their "
            "temporary password and will be prompted to change it on first login."
        )

        uploaded = st.file_uploader("Choose CSV file", type=["csv"])
        if uploaded is not None:
            try:
                df = read_csv_safely(uploaded)
            except Exception as e:
                st.error("Could not parse CSV: " + str(e))
                return

            st.write("Preview:")
            st.dataframe(df.head(20), use_container_width=True)

            ok, errors = validate_csv(df)
            if not ok:
                st.error("CSV failed validation. Fix these issues and re-upload:")
                error_text = "\n".join(f"- {e}" for e in errors[:50])
                st.code(error_text, language=None)
                return

            if st.button("Confirm import"):
                result = bulk_insert_csv(df)
                if result["rolled_back"]:
                    st.error(
                        "Import failed -- the entire batch was rolled back. "
                        "No students were added."
                    )
                else:
                    st.success(
                        f"Inserted: {result['inserted']} | "
                        f"Skipped (duplicates): {result['skipped']}"
                    )
                if result["messages"]:
                    with st.expander("Details"):
                        for m in result["messages"]:
                            st.markdown("- " + m)

    with tab_list:
        st.subheader("All students")

        try:
            df = fetch_students_df()
        except Exception as e:
            st.error("Could not load students: " + str(e))
            return

        if df.empty:
            st.info("No students in the database yet.")
            return

        search = (
            st.text_input(
                "🔍 Search students",
                placeholder="Search by matric, name or email",
            )
            .strip()
            .lower()
        )
        if search:
            mask = (
                df["matric_no"].str.lower().str.contains(search, na=False)
                | df["full_name"].str.lower().str.contains(search, na=False)
                | df["email"].str.lower().str.contains(search, na=False)
            )
            df = df[mask]

        st.dataframe(df, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("**Edit or delete a student**")

        student_ids = df["student_id"].tolist()
        if not student_ids:
            return

        pick = st.selectbox(
            "Select student",
            options=student_ids,
            format_func=lambda sid: (
                "#"
                + str(sid)
                + " -- "
                + df.loc[df.student_id == sid, "matric_no"].values[0]
                + " -- "
                + df.loc[df.student_id == sid, "full_name"].values[0]
            ),
        )

        rec = fetch_student_by_id(pick)
        if rec is None:
            st.warning("Student not found.")
            return

        (
            sid,
            matric_no,
            full_name,
            email,
            level,
            dept_id,
            prog_id,
            user_id,
            username,
            is_active,
        ) = rec

        with st.form("edit_form"):
            new_name = st.text_input("Full name", value=full_name)
            new_email = st.text_input("Email", value=email)
            new_level = st.selectbox(
                "Level of study",
                LEVEL_OPTIONS,
                index=LEVEL_OPTIONS.index(level) if level in LEVEL_OPTIONS else 0,
            )

            depts = fetch_departments()
            dept_names = [d[1] for d in depts]
            current_dept_name = next(
                (n for i, n in depts if i == dept_id), dept_names[0]
            )
            new_dept_name = st.selectbox(
                "Department",
                dept_names,
                index=dept_names.index(current_dept_name),
            )
            new_dept_id = next(i for i, n in depts if n == new_dept_name)

            progs = fetch_programmes(new_dept_id)
            prog_names = [p[1] for p in progs]
            if prog_names:
                current_prog_name = next(
                    (n for pid, n, _ in progs if pid == prog_id), prog_names[0]
                )
                new_prog_name = st.selectbox(
                    "Programme",
                    prog_names,
                    index=(
                        prog_names.index(current_prog_name)
                        if current_prog_name in prog_names
                        else 0
                    ),
                )
                new_prog_id = next(
                    pid for pid, name, _ in progs if name == new_prog_name
                )
            else:
                new_prog_id = prog_id

            col_a, col_b = st.columns(2)
            save = col_a.form_submit_button("Save changes")
            confirm_delete = col_b.checkbox("I want to delete this student")

            if save:
                try:
                    update_student(
                        sid,
                        new_name.strip(),
                        new_email.strip(),
                        new_level,
                        new_dept_id,
                        new_prog_id,
                    )
                    st.success("Student updated.")
                except Exception as e:
                    st.error("Update failed: " + str(e))

        if confirm_delete:
            if st.button("Permanently delete this student", type="primary"):
                try:
                    delete_student(sid)
                    st.success("Student deleted.")
                except Exception as e:
                    st.error("Delete failed: " + str(e))


if __name__ == "__main__":
    st.session_state.setdefault("logged_in", True)
    st.session_state.setdefault("role", "Administrator")
    st.session_state.setdefault("user_id", 1)
    st.session_state.setdefault("username", "admin1")
    render_student_management()
