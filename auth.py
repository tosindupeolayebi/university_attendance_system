"""
auth.py
-------
SIBAS Authentication Module
"""

import bcrypt
from db_connection import get_dict_conn

DEFAULT_TEMP_PASSWORD = "Welcome@1234"


# ─────────────────────────────────────────────
#  Password Hashing
# ─────────────────────────────────────────────


def hash_password(plain_password: str) -> str:
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, stored_hash: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        stored_hash.encode("utf-8"),
    )


# ─────────────────────────────────────────────
#  Login Query
# ─────────────────────────────────────────────


def authenticate_user(email: str, password: str):
    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT user_id, username, email, password_hash, role,
                       is_active, must_change_password
                FROM users
                WHERE email = %s
                """,
                (email,),
            )
            user = cur.fetchone()

            if user is None:
                cur.execute(
                    """
                    SELECT u.user_id, u.username, u.password_hash, u.role,
                           u.is_active, u.must_change_password,
                           COALESCE(s.email, l.email, a.email) AS email,
                           COALESCE(s.full_name, l.full_name, a.full_name) AS full_name
                    FROM users u
                    LEFT JOIN students s ON s.user_id = u.user_id
                    LEFT JOIN lecturers l ON l.user_id = u.user_id
                    LEFT JOIN administrators a ON a.user_id = u.user_id
                    WHERE s.email = %s OR l.email = %s OR a.email = %s
                    """,
                    (email, email, email),
                )
                user = cur.fetchone()

                if user is None:
                    return {"error": "Invalid email"}
                if not user["is_active"]:
                    return {"error": "Account is deactivated"}
                if not verify_password(password, user["password_hash"]):
                    return {"error": "Invalid password"}

                return {
                    "user_id": user["user_id"],
                    "username": user["username"],
                    "email": user["email"],
                    "full_name": user["full_name"],
                    "role": user["role"],
                    "must_change_password": user["must_change_password"],
                }

            if not user["is_active"]:
                return {"error": "Account is deactivated"}
            if not verify_password(password, user["password_hash"]):
                return {"error": "Invalid password"}

            uid = user["user_id"]
            role = user["role"]
            full_name = user["username"]

            if role == "Student":
                cur.execute("SELECT full_name FROM students WHERE user_id = %s", (uid,))
            elif role == "Lecturer":
                cur.execute(
                    "SELECT full_name FROM lecturers WHERE user_id = %s", (uid,)
                )
            elif role == "Administrator":
                cur.execute(
                    "SELECT full_name FROM administrators WHERE user_id = %s", (uid,)
                )

            row = cur.fetchone()
            if row:
                full_name = row["full_name"]

            return {
                "user_id": user["user_id"],
                "username": user["username"],
                "email": user.get("email", email),
                "full_name": full_name,
                "role": user["role"],
                "must_change_password": user["must_change_password"],
            }

    finally:
        conn.close()


# ─────────────────────────────────────────────
#  User Management Queries
# ─────────────────────────────────────────────


def get_all_users():
    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT user_id, username, email, role, is_active
                FROM users
                ORDER BY role, username
                """)
            return cur.fetchall()
    finally:
        conn.close()


def get_departments():
    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT dept_id, dept_name FROM departments ORDER BY dept_name")
            rows = cur.fetchall()
            # Return as list of (dept_id, dept_name) tuples
            return [(r["dept_id"], r["dept_name"]) for r in rows]
    finally:
        conn.close()


def create_user(
    username: str,
    email: str,
    role: str,
    full_name: str,
    staff_number: str = None,
    dept_id: int = None,
):
    if role == "Student":
        raise ValueError("Students must be registered through Student Management.")

    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            # 1. Insert into users
            cur.execute(
                """
                INSERT INTO users (username, email, password_hash, role, is_active, must_change_password)
                VALUES (%s, %s, %s, %s, TRUE, TRUE)
                RETURNING user_id
                """,
                (username, email, hash_password(DEFAULT_TEMP_PASSWORD), role),
            )
            new_id = cur.fetchone()["user_id"]

            # 2. Insert into role-specific table
            if role == "Lecturer":
                if not staff_number or not dept_id:
                    raise ValueError("Lecturer requires a staff number and department.")
                cur.execute(
                    """
                    INSERT INTO lecturers (full_name, email, staff_number, dept_id, user_id)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (full_name, email, staff_number, dept_id, new_id),
                )
            elif role == "Administrator":
                cur.execute(
                    """
                    INSERT INTO administrators (full_name, email, user_id)
                    VALUES (%s, %s, %s)
                    """,
                    (full_name, email, new_id),
                )

            conn.commit()
            return new_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def reset_user_password(user_id: int):
    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET password_hash = %s, must_change_password = TRUE
                WHERE user_id = %s
                """,
                (hash_password(DEFAULT_TEMP_PASSWORD), user_id),
            )
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_user(user_id: int, username: str, email: str, role: str):
    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET username = %s, email = %s, role = %s
                WHERE user_id = %s
                """,
                (username, email, role, user_id),
            )
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_user_password(user_id: int, new_plain_password: str):
    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET password_hash = %s
                WHERE user_id = %s
                """,
                (hash_password(new_plain_password), user_id),
            )
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def set_user_active(user_id: int, is_active: bool):
    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET is_active = %s WHERE user_id = %s",
                (is_active, user_id),
            )
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_user(user_id: int):
    conn = get_dict_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
