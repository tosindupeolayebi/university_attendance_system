import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Load variables from the .env file in the project root
load_dotenv()


def get_conn():
    """Return a new psycopg2 connection to the SIBAS database."""
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "sibas_db"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD"),
        )
        return conn
    except psycopg2.OperationalError as e:
        raise RuntimeError(
            "Could not connect to the database. Check that PostgreSQL is "
            "running and your .env credentials are correct.\n"
            f"Original error: {e}"
        )


def get_dict_conn():
    """Same as get_conn() but cursors return rows as dicts instead of tuples."""
    conn = get_conn()
    conn.cursor_factory = RealDictCursor
    return conn


# Quick connectivity self-test:  python db_connection.py
if __name__ == "__main__":
    try:
        c = get_conn()
        with c.cursor() as cur:
            cur.execute("SELECT version();")
            print("Connected OK:", cur.fetchone()[0])
        c.close()
    except Exception as exc:
        print("Connection FAILED:", exc)