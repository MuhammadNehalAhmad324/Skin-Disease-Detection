"""Create the first administrator account interactively."""
import getpass
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.app.services.auth_service import create_user

email=input("Admin email: ").strip().lower()
name=input("Admin display name: ").strip()
if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):
    raise SystemExit("Enter a valid email.")
password=getpass.getpass("Admin password (10+ characters): ")
confirm=getpass.getpass("Confirm password: ")
if len(password)<10 or password!=confirm:
    raise SystemExit("Passwords must match and contain at least 10 characters.")
try:
    user=create_user(email,name,password,"admin")
except sqlite3.IntegrityError:
    raise SystemExit("An account with that email already exists.")
print(f"Administrator account created: {user['email']}")
