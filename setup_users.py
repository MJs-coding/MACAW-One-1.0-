
import getpass
import sqlite3

from auth import create_auth_database, create_user

create_auth_database()

accounts = [
    ("admin", "admin"),
    ("manager1", "manager"),
    ("manager2", "manager"),
    ("bar", "staff")
]

for username, role in accounts:
    print(f"\nSetting up {username} ({role})")

    password = getpass.getpass("Enter password: ")
    confirm = getpass.getpass("Confirm password: ")

    if password != confirm:
        print("Passwords do not match. Skipping.")
        continue

    if len(password) < 12:
        print("Use a password of at least 12 characters.")
        continue

    try:
        create_user(username, password, role)
        print(f"Created account: {username}")
    except sqlite3.IntegrityError:
        print(f"Account {username} already exists.")
