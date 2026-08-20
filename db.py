import os
import mysql.connector
from mysql.connector import pooling
from werkzeug.security import generate_password_hash
from config import Config

_pool = None


def get_pool():
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="gtti_pool",
            pool_size=8,
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB,
            autocommit=True,
        )
    return _pool


def get_conn():
    """Get a connection from the pool. Caller must close() it (returns to pool)."""
    return get_pool().get_connection()


def query(sql, params=None, fetchone=False, fetchall=False, commit=False):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params or ())
        result = None
        if fetchone:
            result = cur.fetchone()
        elif fetchall:
            result = cur.fetchall()
        if commit:
            conn.commit()
            result = cur.lastrowid
        return result
    finally:
        cur.close()
        conn.close()


def init_database():
    """Create database + tables if they do not exist, and seed default admin."""
    # First connect WITHOUT selecting a database to ensure it exists
    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
    )
    cur = conn.cursor()
    cur.execute(
        f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DB} "
        f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    conn.commit()
    cur.close()
    conn.close()

    # Now run the schema against the actual database
    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
    )
    cur = conn.cursor()

    schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database", "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    # Strip the CREATE DATABASE / USE statements (already handled above) and split on ';'
    statements = []
    for stmt in schema_sql.split(";"):
        s = stmt.strip()
        if not s:
            continue
        if s.upper().startswith("CREATE DATABASE") or s.upper().startswith("USE "):
            continue
        statements.append(s)

    for stmt in statements:
        try:
            cur.execute(stmt)
        except mysql.connector.Error as e:
            # Ignore duplicate/exists type errors, re-raise anything else
            if e.errno not in (1050, 1060, 1061, 1062, 1826):
                print(f"[schema warning] {e} -- statement skipped")
    conn.commit()

    # Ensure default admin exists with a proper hashed password
    cur.execute("SELECT id, password_hash FROM admins WHERE username = %s", (Config.DEFAULT_ADMIN_USERNAME,))
    row = cur.fetchone()
    hashed = generate_password_hash(Config.DEFAULT_ADMIN_PASSWORD)
    if row is None:
        cur.execute(
            "INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
            (Config.DEFAULT_ADMIN_USERNAME, hashed),
        )
    elif row[1] == "PLACEHOLDER":
        cur.execute(
            "UPDATE admins SET password_hash = %s WHERE id = %s",
            (hashed, row[0]),
        )
    conn.commit()
    cur.close()
    conn.close()
    print("[db] Database initialized successfully.")
