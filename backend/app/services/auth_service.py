"""Local password authentication and opaque, revocable browser sessions."""
import hashlib
import hmac
import os
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request

from backend.app.services.history_service import DB_PATH

SESSION_COOKIE = "skinsense_session"
SESSION_DAYS = 7
PBKDF2_ITERATIONS = 310_000


def hash_password(password: str) -> str:
    salt=secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme,iters,salt,digest=encoded.split("$")
        if scheme!="pbkdf2_sha256": return False
        result=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),int(iters)).hex()
        return hmac.compare_digest(result,digest)
    except (ValueError,TypeError):
        return False


def create_user(email: str, display_name: str, password: str, role: str="user"):
    email=email.strip().lower()
    if role not in {"user","doctor","admin"}: raise ValueError("Invalid role")
    uid=str(uuid.uuid4())
    conn=sqlite3.connect(DB_PATH)
    try:
        conn.execute("INSERT INTO users(id,email,display_name,password_hash,role,is_active,created_at) VALUES(?,?,?,?,?,1,?)",
                     (uid,email,display_name.strip(),hash_password(password),role,datetime.now(timezone.utc).isoformat()))
        conn.commit()
    finally: conn.close()
    return {"id":uid,"email":email,"display_name":display_name.strip(),"role":role}


def authenticate(email: str, password: str):
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    row=conn.execute("SELECT * FROM users WHERE email=?",(email.strip().lower(),)).fetchone();conn.close()
    if not row or not row["is_active"] or not verify_password(password,row["password_hash"]):
        return None
    return {"id":row["id"],"email":row["email"],"display_name":row["display_name"],"role":row["role"]}


def create_session(user_id: str) -> str:
    token=secrets.token_urlsafe(48)
    token_hash=hashlib.sha256(token.encode()).hexdigest()
    now=datetime.now(timezone.utc)
    conn=sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)",
                 (token_hash,user_id,(now+timedelta(days=SESSION_DAYS)).isoformat(),now.isoformat()))
    conn.commit();conn.close();return token


def get_current_user(request: Request):
    token=request.cookies.get(SESSION_COOKIE)
    if not token: raise HTTPException(status_code=401,detail="Please sign in.")
    token_hash=hashlib.sha256(token.encode()).hexdigest()
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    row=conn.execute("""SELECT u.id,u.email,u.display_name,u.role,u.is_active,s.expires_at
        FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=?""",(token_hash,)).fetchone()
    if row and datetime.fromisoformat(row["expires_at"]) <= datetime.now(timezone.utc):
        conn.execute("DELETE FROM sessions WHERE token_hash=?",(token_hash,));conn.commit();row=None
    conn.close()
    if not row or not row["is_active"]: raise HTTPException(status_code=401,detail="Session expired. Please sign in again.")
    return {"id":row["id"],"email":row["email"],"display_name":row["display_name"],"role":row["role"]}


def require_role(user, role: str):
    if user["role"] != role:
        raise HTTPException(status_code=403,detail="This account is not allowed to perform that action.")
    return user


def revoke_session(token: str):
    token_hash=hashlib.sha256(token.encode()).hexdigest()
    conn=sqlite3.connect(DB_PATH);conn.execute("DELETE FROM sessions WHERE token_hash=?",(token_hash,));conn.commit();conn.close()


def set_session_cookie(response, token: str):
    secure=os.getenv("SESSION_COOKIE_SECURE","false").lower() in {"1","true","yes"}
    response.set_cookie(SESSION_COOKIE,token,max_age=SESSION_DAYS*24*60*60,httponly=True,secure=secure,samesite="lax",path="/")
