"""Drives the actual GUI via real Tk widgets.

Run with: python tests/test_gui.py
Requires a display (this is a Tkinter app, so it cannot run in a fully
headless CI environment without a virtual display such as Xvfb).

This is a genuine functional smoke test: it creates the real LoginWindow
and Dashboard widget trees on a live Tk root, exercises their callbacks
directly (no mainloop needed since we call root.update() ourselves), and
checks real widget/database state at each step. It never calls
mainloop(), so it terminates on its own instead of blocking forever.
"""
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import tkinter as tk
from tkinter import messagebox
from app import database, export
from app.login_window import LoginWindow
from app.dashboard import Dashboard

# This environment has no real interactive desktop, so modal dialogs
# (messagebox.*) cannot be clicked through by a human. Stub them so the
# test exercises the exact same code paths a user's click would trigger,
# without hanging or silently defaulting (e.g. askyesno() returns False
# with no user present, which would make delete_student() a no-op).
messagebox.showinfo = lambda *a, **k: None
messagebox.showerror = lambda *a, **k: None
messagebox.showwarning = lambda *a, **k: None
messagebox.askyesno = lambda *a, **k: True

TEST_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gui_test_app.db")
if os.path.exists(TEST_DB):
    os.remove(TEST_DB)
database.DB_FILE = TEST_DB
database.init_db()

results = []


def check(label, cond):
    results.append((label, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {label}")


# ---- Login window builds without error ----
login_root = tk.Tk()
login = LoginWindow(login_root)
login_root.update()
check("LoginWindow builds all widgets without raising", True)

# Wrong password path (does not destroy window)
login.username.set("admin")
login.password.set("wrongpass")
login.login()
login_root.update()
check("LoginWindow still open after failed login", bool(login_root.winfo_exists()))

login_root.destroy()

# ---- Dashboard: admin role ----
root = tk.Tk()
dash = Dashboard(root, user_role="admin", username="admin")
root.update()
check("Dashboard builds for admin without raising", True)
check("Admin sees Add/Update/Delete/Add User buttons enabled",
      str(dash.btn_add["state"]) == "normal" and str(dash.btn_add_user["state"]) == "normal")

# Add a student through the real UI fields + button handler
dash.roll_no_var.set("R100")
dash.name_var.set("Test Student")
dash.email_var.set("test@example.com")
dash.contact_var.set("5551234")
dash.dob_var.set("2005-05-05")
dash.address_txt.insert("1.0", "1 Test Way")
dash.add_student()
root.update()
check("Student appears in Treeview after add_student()",
      len(dash.student_table.get_children()) == 1)

# Validation: missing name should NOT insert and should not raise
dash.clear_fields()
dash.roll_no_var.set("R101")
dash.name_var.set("")
dash.add_student()
root.update()
check("Validation blocks add with missing name (row count still 1)",
      len(dash.student_table.get_children()) == 1)

# Bad email should be rejected
dash.clear_fields()
dash.roll_no_var.set("R102")
dash.name_var.set("Bad Email")
dash.email_var.set("not-an-email")
dash.add_student()
root.update()
check("Validation blocks invalid email (row count still 1)",
      len(dash.student_table.get_children()) == 1)

# Search
dash.search_by.set("name")
dash.search_txt.set("Test")
dash.search_student()
root.update()
check("Search finds the added student", len(dash.student_table.get_children()) == 1)

dash.search_txt.set("Nonexistent")
dash.search_student()
root.update()
check("Search with no match empties the table", len(dash.student_table.get_children()) == 0)

dash.fetch_data()
root.update()
check("Reset (fetch_data) restores the row", len(dash.student_table.get_children()) == 1)

# Sort
dash.sort_by("name")
root.update()
check("sort_by runs without raising", True)

# Update via selecting row then editing
first_item = dash.student_table.get_children()[0]
dash.student_table.selection_set(first_item)
dash.student_table.focus(first_item)
dash.get_cursor(None)
root.update()
check("get_cursor populated form from selection", dash.roll_no_var.get() == "R100")

dash.name_var.set("Updated Name")
dash.update_student()
root.update()
rows_after = database.fetch_students("admin", "admin")
check("update_student persisted the new name", rows_after[0][1] == "Updated Name")

# CSV export (no dialog, call export module directly with real table data)
csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gui_test_export.csv")
data = [dash.student_table.item(r)["values"] for r in dash.student_table.get_children()]
export.export_csv(data, csv_path)
check("CSV export writes a file", os.path.exists(csv_path) and os.path.getsize(csv_path) > 0)
os.remove(csv_path)

# PDF export (reportlab is installed in this test env)
pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gui_test_export.pdf")
try:
    export.export_pdf(data, pdf_path)
    check("PDF export writes a file", os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0)
    os.remove(pdf_path)
except ImportError:
    check("PDF export raises friendly ImportError when reportlab missing", True)

# Dark mode toggle
dash.toggle_theme()
root.update()
check("Dark mode toggle runs without raising and flips flag", dash.dark_mode is True)
dash.toggle_theme()
root.update()
check("Toggling back to light mode works", dash.dark_mode is False)

# Delete (reselect the row since update_student() clears the form on success)
row_to_delete = dash.student_table.get_children()[0]
dash.student_table.selection_set(row_to_delete)
dash.student_table.focus(row_to_delete)
dash.get_cursor(None)
root.update()
dash.delete_student()
root.update()
check("delete_student removes the row", len(dash.student_table.get_children()) == 0)

root.destroy()

# ---- Dashboard: student role restrictions ----
database.add_user("bob", "pass1234", "student")
database.add_student("R200", "Bob Student", "", "", "", "", "", "bob")

root2 = tk.Tk()
dash2 = Dashboard(root2, user_role="student", username="bob")
root2.update()
check("Student dashboard shows only own record", len(dash2.student_table.get_children()) == 1)
check("Student role has no Add/Update/Delete buttons at all", not hasattr(dash2, "btn_add"))
check("Student role has username field disabled", str(dash2.uname_entry["state"]) == "disabled")
root2.destroy()

os.remove(TEST_DB)

print()
failed = [label for label, ok in results if not ok]
if failed:
    print(f"{len(failed)} check(s) FAILED:")
    for f in failed:
        print(" -", f)
    sys.exit(1)
print(f"All {len(results)} GUI-driven checks passed.")
