"""Create a doctor account interactively; public signup can never create doctors."""
import getpass
import re
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.app.services.auth_service import create_user

email=input("Doctor email: ").strip().lower()
name=input("Doctor display name: ").strip()
if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):
    raise SystemExit("Enter a valid email.")
password=getpass.getpass("Doctor password (10+ characters): ")
confirm=getpass.getpass("Confirm password: ")
if len(password)<10 or password!=confirm:
    raise SystemExit("Passwords must match and contain at least 10 characters.")
try:
    user=create_user(email,name,password,"doctor")
except Exception as exc:
    raise SystemExit(f"Doctor account was not created: {exc}")
print(f"Doctor account created: {user['email']}")
