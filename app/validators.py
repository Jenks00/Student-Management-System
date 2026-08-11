"""Small, dependency-free input validation helpers for the UI layer.

Each function returns an error message string when the input is invalid,
or None when it is fine. Keeping this separate from the widgets makes the
rules easy to unit test and reuse.
"""

import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CONTACT_RE = re.compile(r"^[0-9+\-\s()]{6,20}$")


def validate_student_form(roll_no, name, email, contact, dob):
    """Validate the Manage Students form. Returns a list of error strings."""
    errors = []

    if not roll_no.strip():
        errors.append("Roll No is required.")
    if not name.strip():
        errors.append("Name is required.")

    if email.strip() and not EMAIL_RE.match(email.strip()):
        errors.append("Email address is not valid.")

    if contact.strip() and not CONTACT_RE.match(contact.strip()):
        errors.append("Contact number looks invalid (use digits, spaces, + or -).")

    if dob.strip() and not DATE_RE.match(dob.strip()):
        errors.append("D.O.B must be in YYYY-MM-DD format.")

    return errors


def validate_new_user(username, password):
    errors = []
    if not username.strip():
        errors.append("Username is required.")
    if not password:
        errors.append("Password is required.")
    elif len(password) < 4:
        errors.append("Password must be at least 4 characters.")
    return errors
