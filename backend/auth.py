
import os
import sqlite3
import hashlib
import secrets
import re
from pathlib import Path
from contextlib import contextmanager


# Database location
BASE_DIR = Path(__file__).resolve().parent.parent
def database_path():
    """Use the persistent mounted directory in hosted mode; never silently fall back."""
    hosted = os.environ.get("APP_DEPLOYMENT") == "1" or bool(os.environ.get("RAILWAY_ENVIRONMENT"))
    mount = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH")
    configured = os.environ.get("APP_DATA_DIR") or mount
    if hosted:
        if os.environ.get("RAILWAY_ENVIRONMENT") and not mount:
            raise RuntimeError("Attach a persistent Railway volume before starting the server.")
        if not configured:
            raise RuntimeError("APP_DATA_DIR must point to persistent storage.")
    if configured:
        directory = Path(configured)
        if not directory.is_absolute() or not directory.is_dir():
            raise RuntimeError("The persistent data directory must already exist and be absolute.")
        if mount and directory.resolve() != Path(mount).resolve():
            raise RuntimeError("APP_DATA_DIR must match the Railway volume mount path.")
        return directory / "learning.db"
    return BASE_DIR / "database" / "learning.db"


DB_PATH = database_path()


# Connect to database and close connection automatically
@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# Hash password
def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200000
    ).hex()

    return salt + "$" + password_hash


# Verify password
def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split("$")

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            200000
        ).hex()

        return secrets.compare_digest(new_hash, original_hash)

    except (ValueError, AttributeError):
        return False


# Validate email
def valid_email(email):
    pattern = r"^[\w.-]+@[\w.-]+\.[A-Za-z]{2,}$"
    return bool(re.fullmatch(pattern, email))


# Register a new student
def register_user(name, email, password):

    if not name or not email or not password:
        return False, "All fields are required"

    name = name.strip()
    email = email.strip().lower()

    if not name:
        return False, "Name is required"

    if not valid_email(email):
        return False, "Invalid email address"

    if len(password) < 8:
        return False, "Password must be at least 8 characters"

    try:
        with get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute(
                "SELECT id FROM students WHERE email = ?",
                (email,)
            )

            if cursor.fetchone():
                return False, "Email already exists"

            password_hash = hash_password(password)

            cursor.execute(
                """
                INSERT INTO students (name, email, password_hash)
                VALUES (?, ?, ?)
                """,
                (name, email, password_hash)
            )

        return True, "Account created successfully"

    except sqlite3.IntegrityError:
        return False, "Email already exists"

    except sqlite3.OperationalError:
        return False, "Database or students table is not ready"


# Login an existing student
def login_user(email, password):

    if not email or not password:
        return False, "Email and password are required"

    email = email.strip().lower()

    if not valid_email(email):
        return False, "Invalid email or password"

    try:
        with get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id, name, email, password_hash
                FROM students
                WHERE email = ?
                """,
                (email,)
            )

            student = cursor.fetchone()

        if student is None:
            return False, "Invalid email or password"

        student_id, name, email, stored_hash = student

        if not verify_password(password, stored_hash):
            return False, "Invalid email or password"

        return True, {
            "id": student_id,
            "name": name,
            "email": email
        }

    except sqlite3.OperationalError:
        return False, "Database or students table is not ready"




# Change the password of an existing student
def change_password(student_id, old_password, new_password, confirm_password):

    if not old_password or not new_password or not confirm_password:
        return False, "All fields are required"

    if len(new_password) < 8:
        return False, "New password must be at least 8 characters"

    if new_password != confirm_password:
        return False, "New passwords do not match"

    if old_password == new_password:
        return False, "New password must be different from old password"

    try:
        with get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT password_hash
                FROM students
                WHERE id = ?
                """,
                (student_id,)
            )

            student = cursor.fetchone()

            if student is None:
                return False, "Student account not found"

            stored_hash = student[0]

            if not verify_password(old_password, stored_hash):
                return False, "Old password is incorrect"

            new_hash = hash_password(new_password)

            cursor.execute(
                """
                UPDATE students
                SET password_hash = ?
                WHERE id = ?
                """,
                (new_hash, student_id)
            )

        return True, "Password changed successfully"

    except sqlite3.OperationalError:
        return False, "Database error while changing password"

