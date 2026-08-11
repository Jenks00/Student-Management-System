"""Data access layer for the Student Management System.

Everything that talks to SQLite lives here so the UI code stays free of
raw SQL. The database file is created automatically the first time the
application runs (see init_db) and is never committed to version control.
"""

import hashlib
import os
import sqlite3

# The database lives next to this package so the app works no matter
# what directory it is launched from.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_FILE = os.path.join(BASE_DIR, "app.db")

VALID_ROLES = ("admin", "staff", "student")
SEARCHABLE_FIELDS = ("roll_no", "name", "contact", "username")


class DuplicateError(Exception):
    """Raised when an insert/update violates a uniqueness constraint."""


def db_connect():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str) -> str:
    """One-way hash for storing passwords (no plaintext in the database)."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db():
    """Create tables if they do not exist yet and seed a default admin."""
    conn = db_connect()
    try:
        c = conn.cursor()

        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin','staff','student'))
            )
        """)

        # username is UNIQUE so one login links to at most one student record
        c.execute("""
            CREATE TABLE IF NOT EXISTS students (
                roll_no TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT,
                gender TEXT,
                contact TEXT,
                dob TEXT,
                address TEXT,
                username TEXT UNIQUE,
                FOREIGN KEY (username) REFERENCES users(username) ON DELETE SET NULL
            )
        """)

        c.execute("SELECT 1 FROM users WHERE username='admin'")
        if not c.fetchone():
            c.execute(
                "INSERT INTO users (username, password, role) VALUES (?,?,?)",
                ("admin", hash_password("admin123"), "admin"),
            )
        conn.commit()
    finally:
        conn.close()


# ------------------------ Auth ------------------------
def verify_login(username: str, password: str):
    """Return the user's role if credentials match, else None."""
    conn = db_connect()
    try:
        c = conn.cursor()
        c.execute("SELECT role FROM users WHERE username=? AND password=?",
                  (username, hash_password(password)))
        row = c.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def add_user(username: str, password: str, role: str):
    if role not in VALID_ROLES:
        raise ValueError(f"Invalid role: {role}")
    conn = db_connect()
    try:
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password, role) VALUES (?,?,?)",
                      (username, hash_password(password), role))
            conn.commit()
        except sqlite3.IntegrityError as exc:
            raise DuplicateError("Username already exists.") from exc
    finally:
        conn.close()


# ------------------------ Student CRUD ------------------------
def _normalize_username(username: str):
    username = (username or "").strip()
    return username or None


def add_student(roll_no, name, email, gender, contact, dob, address, username):
    conn = db_connect()
    try:
        c = conn.cursor()
        try:
            c.execute("""
                INSERT INTO students (roll_no, name, email, gender, contact, dob, address, username)
                VALUES (?,?,?,?,?,?,?,?)
            """, (roll_no, name, email, gender, contact, dob, address,
                  _normalize_username(username)))
            conn.commit()
        except sqlite3.IntegrityError as exc:
            raise DuplicateError(f"Duplicate Roll No / Username conflict.\n{exc}") from exc
    finally:
        conn.close()


def update_student(roll_no, name, email, gender, contact, dob, address, username):
    conn = db_connect()
    try:
        c = conn.cursor()
        try:
            c.execute("""
                UPDATE students SET
                    name=?, email=?, gender=?, contact=?, dob=?, address=?, username=?
                WHERE roll_no=?
            """, (name, email, gender, contact, dob, address,
                  _normalize_username(username), roll_no))
            conn.commit()
            return c.rowcount
        except sqlite3.IntegrityError as exc:
            raise DuplicateError(f"Username is already linked to another student.\n{exc}") from exc
    finally:
        conn.close()


def delete_student(roll_no):
    conn = db_connect()
    try:
        c = conn.cursor()
        c.execute("DELETE FROM students WHERE roll_no=?", (roll_no,))
        conn.commit()
        return c.rowcount
    finally:
        conn.close()


def fetch_students(role, username):
    """Return all students, or just the caller's own record for the 'student' role."""
    conn = db_connect()
    try:
        c = conn.cursor()
        if role == "student":
            c.execute(
                "SELECT roll_no, name, email, gender, contact, dob, address, username "
                "FROM students WHERE username=? ORDER BY name", (username,))
        else:
            c.execute(
                "SELECT roll_no, name, email, gender, contact, dob, address, username "
                "FROM students ORDER BY name")
        return c.fetchall()
    finally:
        conn.close()


def search_students(role, username, field, value):
    if field not in SEARCHABLE_FIELDS:
        field = "name"

    conn = db_connect()
    try:
        c = conn.cursor()
        like_val = f"%{value}%"
        if role == "student":
            c.execute(
                f"SELECT roll_no, name, email, gender, contact, dob, address, username "
                f"FROM students WHERE username=? AND {field} LIKE ? ORDER BY name",
                (username, like_val))
        else:
            c.execute(
                f"SELECT roll_no, name, email, gender, contact, dob, address, username "
                f"FROM students WHERE {field} LIKE ? ORDER BY name",
                (like_val,))
        return c.fetchall()
    finally:
        conn.close()
