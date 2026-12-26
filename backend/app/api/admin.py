import re
import sqlite3
from fastapi import APIRouter,Depends,HTTPException,Query
from pydantic import BaseModel,Field
from backend.app.services.auth_service import get_current_user,create_user
from backend.app.services.history_service import DB_PATH,list_admin_records,get_assessment

router=APIRouter(prefix="/admin",tags=["Administrator"])

def admin_only(user=Depends(get_current_user)):
    if user["role"]!="admin": raise HTTPException(403,"Administrator access required.")
    return user

class DoctorCreate(BaseModel):
    email: str=Field(min_length=5,max_length=254)
    display_name: str=Field(min_length=1,max_length=100)
    password: str=Field(min_length=10,max_length=200)

@router.get("/patients")
def all_patients(q: str=Query("",max_length=100),admin=Depends(admin_only)):
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row;like=f"%{q.strip()}%"
    rows=conn.execute("""SELECT u.id,u.email,u.display_name,u.created_at,COUNT(a.id) AS assessment_count,
        MAX(a.created_at) AS last_assessment FROM users u LEFT JOIN assessments a ON a.owner_user_id=u.id
        WHERE u.role='user' AND (u.is_active=1 OR u.id='legacy-imported') AND (?='' OR u.email LIKE ? OR u.display_name LIKE ?)
        GROUP BY u.id ORDER BY u.display_name COLLATE NOCASE""",(q.strip(),like,like)).fetchall();conn.close()
    return [dict(row) for row in rows]

@router.get("/records")
def all_records(q: str=Query("",max_length=100),admin=Depends(admin_only)):
    return list_admin_records(q)

@router.get("/assessments/{assessment_id}")
def full_report(assessment_id: str,admin=Depends(admin_only)):
    record=get_assessment(assessment_id)
    if not record: raise HTTPException(404,"Assessment record not found.")
    return record

@router.get("/doctors")
def doctors(admin=Depends(admin_only)):
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    rows=conn.execute("SELECT id,email,display_name,is_active,created_at FROM users WHERE role='doctor' ORDER BY display_name").fetchall();conn.close()
    return [dict(row) for row in rows]

@router.post("/doctors",status_code=201)
def create_doctor(payload: DoctorCreate,admin=Depends(admin_only)):
    email=payload.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email): raise HTTPException(400,"Enter a valid email address.")
    try: return create_user(email,payload.display_name,payload.password,"doctor")
    except sqlite3.IntegrityError: raise HTTPException(409,"An account with this email already exists.")
