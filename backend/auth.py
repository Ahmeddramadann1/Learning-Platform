
import sqlite3
import hashlib
import secrets
import re
from pathlib import Path
from contextlib import contextmanager


# Database location
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "learning.db"


# Connect to database and close connection automatically
@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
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



