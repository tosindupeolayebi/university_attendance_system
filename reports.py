"""
reports.py

"""

from db_connection import get_conn

def _ensure_settings_table():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS system_settings (
                    key   VARCHAR(100) PRIMARY KEY,
                    value TEXT NOT NULL
                );
                INSERT INTO system_settings (key, value)
                VALUES ('attendance_threshold', '80')
                ON CONFLICT (key) DO NOTHING;
            """)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


_ensure_settings_table()


def get_threshold() -> float:
    """Return the currently configured attendance threshold (default 80)."""
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT value FROM system_settings WHERE key = 'attendance_threshold';"
            )
            row = cur.fetchone()
            return float(row[0]) if row else 80.0
    finally:
        conn.close()


def set_threshold(value: float) -> None:
    if not (0 <= value <= 100):
        raise ValueError("Threshold must be between 0 and 100.")
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO system_settings (key, value)
                VALUES ('attendance_threshold', %s)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value;
                """,
                (str(value),),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Core attendance query — (sessions_present / total_sessions) × 100
# ---------------------------------------------------------------------------

def get_attendance_by_student(user_id: int) -> list:
    sql = """
        SELECT
            c.course_code,
            c.course_title,
            COUNT(ar.record_id) FILTER (WHERE ar.status = 'Present') AS sessions_present,
            COUNT(DISTINCT s.sess_id)                                  AS total_sessions,
            CASE
                WHEN COUNT(DISTINCT s.sess_id) = 0 THEN 0
                ELSE ROUND(
                    COUNT(ar.record_id) FILTER (WHERE ar.status = 'Present')
                    * 100.0 / COUNT(DISTINCT s.sess_id), 2
                )
            END AS attendance_pct
        FROM students st
        JOIN course_enrollment ce  ON ce.student_id = st.student_id
        JOIN courses c             ON c.course_id   = ce.course_id
        JOIN attendance_sessions s ON s.course_id   = c.course_id
        LEFT JOIN attendance_records ar
            ON ar.sess_id     = s.sess_id
            AND ar.student_id = st.student_id
        WHERE st.user_id = %s
        GROUP BY c.course_code, c.course_title
        ORDER BY c.course_code;
    """
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (user_id,))
            return cur.fetchall()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Eligibility — system-wide
# ---------------------------------------------------------------------------

def get_ineligible_students(threshold: float = None) -> list:
    if threshold is None:
        threshold = get_threshold()

    sql = """
        SELECT
            st.matric_no,
            st.full_name,
            d.dept_name,
            c.course_code,
            c.course_title,
            ROUND(
                COUNT(ar.record_id) FILTER (WHERE ar.status = 'Present')
                * 100.0 / NULLIF(COUNT(DISTINCT s.sess_id), 0), 2
            ) AS attendance_pct
        FROM students st
        JOIN departments d         ON d.dept_id    = st.dept_id
        JOIN course_enrollment ce  ON ce.student_id = st.student_id
        JOIN courses c             ON c.course_id   = ce.course_id
        JOIN attendance_sessions s ON s.course_id   = c.course_id
        LEFT JOIN attendance_records ar
            ON ar.sess_id     = s.sess_id
            AND ar.student_id = st.student_id
        GROUP BY st.matric_no, st.full_name, d.dept_name,
                 c.course_code, c.course_title
        HAVING ROUND(
            COUNT(ar.record_id) FILTER (WHERE ar.status = 'Present')
            * 100.0 / NULLIF(COUNT(DISTINCT s.sess_id), 0), 2
        ) < %s
        ORDER BY st.full_name, c.course_code;
    """
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (threshold,))
            return cur.fetchall()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Admin report queries
# ---------------------------------------------------------------------------

def get_department_summary(threshold: float = None) -> list:
    """
    Per-department attendance summary.

    Returns list of tuples:
        (dept_name, total_students, avg_attendance_pct, eligible_count, ineligible_count)
    """
    if threshold is None:
        threshold = get_threshold()

    sql = """
        WITH student_course_pct AS (
            SELECT
                st.student_id,
                st.dept_id,
                c.course_id,
                ROUND(
                    COUNT(ar.record_id) FILTER (WHERE ar.status = 'Present')
                    * 100.0 / NULLIF(COUNT(DISTINCT s.sess_id), 0), 2
                ) AS pct
            FROM students st
            JOIN course_enrollment ce  ON ce.student_id = st.student_id
            JOIN courses c             ON c.course_id   = ce.course_id
            JOIN attendance_sessions s ON s.course_id   = c.course_id
            LEFT JOIN attendance_records ar
                ON ar.sess_id = s.sess_id AND ar.student_id = st.student_id
            GROUP BY st.student_id, st.dept_id, c.course_id
        )
        SELECT
            d.dept_name,
            COUNT(DISTINCT scp.student_id)               AS total_students,
            ROUND(AVG(scp.pct), 2)                       AS avg_attendance_pct,
            COUNT(*) FILTER (WHERE scp.pct >= %s)        AS eligible_count,
            COUNT(*) FILTER (WHERE scp.pct < %s)         AS ineligible_count
        FROM student_course_pct scp
        JOIN departments d ON d.dept_id = scp.dept_id
        GROUP BY d.dept_name
        ORDER BY d.dept_name;
    """
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (threshold, threshold))
            return cur.fetchall()
    finally:
        conn.close()


def get_course_breakdown(threshold: float = None) -> list:
    if threshold is None:
        threshold = get_threshold()

    sql = """
        WITH student_course_pct AS (
            SELECT
                c.course_id,
                c.course_code,
                c.course_title,
                c.dept_id,
                st.student_id,
                ROUND(
                    COUNT(ar.record_id) FILTER (WHERE ar.status = 'Present')
                    * 100.0 / NULLIF(COUNT(DISTINCT s.sess_id), 0), 2
                ) AS pct
            FROM students st
            JOIN course_enrollment ce  ON ce.student_id = st.student_id
            JOIN courses c             ON c.course_id   = ce.course_id
            JOIN attendance_sessions s ON s.course_id   = c.course_id
            LEFT JOIN attendance_records ar
                ON ar.sess_id = s.sess_id AND ar.student_id = st.student_id
            GROUP BY c.course_id, c.course_code, c.course_title,
                     c.dept_id, st.student_id
        )
        SELECT
            scp.course_code,
            scp.course_title,
            d.dept_name,
            COUNT(DISTINCT scp.student_id)               AS enrolled_students,
            ROUND(AVG(scp.pct), 2)                       AS avg_attendance_pct,
            COUNT(*) FILTER (WHERE scp.pct >= %s)        AS eligible_count,
            COUNT(*) FILTER (WHERE scp.pct < %s)         AS ineligible_count
        FROM student_course_pct scp
        JOIN departments d ON d.dept_id = scp.dept_id
        GROUP BY scp.course_code, scp.course_title, d.dept_name
        ORDER BY scp.course_code;
    """
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (threshold, threshold))
            return cur.fetchall()
    finally:
        conn.close()


def get_individual_report(student_id: int, threshold: float = None) -> dict:
    if threshold is None:
        threshold = get_threshold()

    student_sql = """
        SELECT st.matric_no, st.full_name, st.email,
               d.dept_name, p.prog_name, st.level_of_study
        FROM students st
        JOIN departments d ON d.dept_id = st.dept_id
        JOIN programmes  p ON p.prog_id = st.prog_id
        WHERE st.student_id = %s;
    """
    course_sql = """
        SELECT
            c.course_code,
            c.course_title,
            COUNT(ar.record_id) FILTER (WHERE ar.status = 'Present') AS sessions_present,
            COUNT(DISTINCT s.sess_id)                                  AS total_sessions,
            ROUND(
                COUNT(ar.record_id) FILTER (WHERE ar.status = 'Present')
                * 100.0 / NULLIF(COUNT(DISTINCT s.sess_id), 0), 2
            ) AS attendance_pct
        FROM course_enrollment ce
        JOIN courses c             ON c.course_id   = ce.course_id
        JOIN attendance_sessions s ON s.course_id   = c.course_id
        LEFT JOIN attendance_records ar
            ON ar.sess_id = s.sess_id AND ar.student_id = ce.student_id
        WHERE ce.student_id = %s
        GROUP BY c.course_code, c.course_title
        ORDER BY c.course_code;
    """
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(student_sql, (student_id,))
            student = cur.fetchone()
            cur.execute(course_sql, (student_id,))
            raw_courses = cur.fetchall()
    finally:
        conn.close()

    courses = [
        (*row, float(row[4] or 0) >= threshold)
        for row in raw_courses
    ]
    return {"student": student, "courses": courses}


def get_all_students() -> list:
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT student_id, matric_no, full_name FROM students ORDER BY full_name;"
            )
            return cur.fetchall()
    finally:
        conn.close()


def get_student_session_detail(user_id: int, course_code: str) -> list:
    sql = """
        SELECT
            s.sess_title,
            s.sess_date,
            COALESCE(ar.status, 'No Record') AS status
        FROM students st
        JOIN course_enrollment ce  ON ce.student_id = st.student_id
        JOIN courses c             ON c.course_id   = ce.course_id
        JOIN attendance_sessions s ON s.course_id   = c.course_id
        LEFT JOIN attendance_records ar
            ON ar.sess_id     = s.sess_id
            AND ar.student_id = st.student_id
        WHERE st.user_id = %s
          AND c.course_code = %s
        ORDER BY s.sess_date ASC;
    """
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (user_id, course_code))
            return cur.fetchall()
    finally:
        conn.close()
