"""Standalone verification of the database layer.

Run with: python tests/test_database.py
Runs against a throwaway sqlite file in this folder, so it never touches
the real app.db.
"""
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from app import database

TEST_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_app.db")
if os.path.exists(TEST_DB):
    os.remove(TEST_DB)
database.DB_FILE = TEST_DB

failures = []


def check(label, cond):
    status = "PASS" if cond else "FAIL"
    print(f"[{status}] {label}")
    if not cond:
        failures.append(label)


# init + seeded admin (hashed, not plaintext)
database.init_db()
import sqlite3
conn = sqlite3.connect(TEST_DB)
row = conn.execute("SELECT password FROM users WHERE username='admin'").fetchone()
conn.close()
check("admin seeded", row is not None)
check("admin password is hashed, not plaintext", row[0] != "admin123" and len(row[0]) == 64)

# login
check("admin login with correct password", database.verify_login("admin", "admin123") == "admin")
check("admin login with wrong password fails", database.verify_login("admin", "wrong") is None)
check("login with unknown user fails", database.verify_login("nobody", "x") is None)

# add_user + duplicate
database.add_user("alice", "pass123", "staff")
check("verify_login works for new user", database.verify_login("alice", "pass123") == "staff")
try:
    database.add_user("alice", "other", "student")
    check("duplicate username raises DuplicateError", False)
except database.DuplicateError:
    check("duplicate username raises DuplicateError", True)

# student CRUD
database.add_student("R001", "John Doe", "john@example.com", "Male", "12345", "2000-01-01", "123 St", None)
rows = database.fetch_students("admin", "admin")
check("fetch_students returns inserted row", len(rows) == 1 and rows[0][1] == "John Doe")

database.add_student("R002", "Jane Roe", "jane@example.com", "Female", "54321", "2001-02-02", "456 Ave", "alice")
rows = database.fetch_students("admin", "admin")
check("fetch_students returns both rows ordered by name", [r[1] for r in rows] == ["Jane Roe", "John Doe"])

# role scoping: student only sees own linked record
rows = database.fetch_students("student", "alice")
check("student role sees only own record", len(rows) == 1 and rows[0][7] == "alice")

# duplicate roll_no
try:
    database.add_student("R001", "Dup", "", "", "", "", "", None)
    check("duplicate roll_no raises DuplicateError", False)
except database.DuplicateError:
    check("duplicate roll_no raises DuplicateError", True)

# update
updated = database.update_student("R001", "John Updated", "john2@example.com", "Male",
                                   "999", "2000-01-01", "New Addr", None)
check("update_student reports 1 row updated", updated == 1)
rows = database.fetch_students("admin", "admin")
names = {r[0]: r[1] for r in rows}
check("update_student actually changed the name", names["R001"] == "John Updated")

updated_missing = database.update_student("R999", "Nobody", "", "", "", "", "", None)
check("update_student on missing roll_no returns 0", updated_missing == 0)

# search
results = database.search_students("admin", "admin", "name", "Jane")
check("search_students finds partial match", len(results) == 1 and results[0][1] == "Jane Roe")

results = database.search_students("admin", "admin", "not_a_real_field", "Jane")
check("search_students falls back to 'name' for invalid field", len(results) == 1)

# delete
deleted = database.delete_student("R001")
check("delete_student reports 1 row deleted", deleted == 1)
deleted_again = database.delete_student("R001")
check("deleting again reports 0 rows deleted", deleted_again == 0)
rows = database.fetch_students("admin", "admin")
check("record actually removed", len(rows) == 1)

# validators
from app import validators
check("valid form passes", validators.validate_student_form("R1", "Name", "a@b.com", "123456", "2020-01-01") == [])
check("invalid email caught", any("Email" in e for e in validators.validate_student_form("R1", "Name", "bad", "", "")))
check("invalid date caught", any("D.O.B" in e for e in validators.validate_student_form("R1", "Name", "", "", "01/01/2020")))
check("missing roll/name caught", len(validators.validate_student_form("", "", "", "", "")) == 2)

os.remove(TEST_DB)

print()
if failures:
    print(f"{len(failures)} check(s) FAILED:")
    for f in failures:
        print(" -", f)
    sys.exit(1)
else:
    print("All checks passed.")
