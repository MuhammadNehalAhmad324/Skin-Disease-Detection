import sqlite3
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from backend.app.services.auth_service import get_current_user
from backend.app.services.history_service import (DB_PATH, list_history, get_assessment,
    update_doctor_note, doctor_has_patient_access, doctor_has_assessment_access)

router=APIRouter(prefix="/doctor",tags=["Doctor administration"])

def doctor_only(user=Depends(get_current_user)):
    if user["role"]!="doctor": raise HTTPException(403,"Doctor access required.")
    return user

class NoteInput(BaseModel):
    note: str=Field(max_length=5000)

@router.get("/patients")
def patients(q: str=Query("",max_length=100),doctor=Depends(doctor_only)):
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    like=f"%{q.strip()}%"
    rows=conn.execute("""SELECT u.id,u.email,u.display_name,u.created_at,
        COUNT(a.id) AS assessment_count,MAX(a.created_at) AS last_assessment
        FROM users u LEFT JOIN assessments a ON a.owner_user_id=u.id
        WHERE u.role='user' AND (u.is_active=1 OR u.id='legacy-imported') AND (?='' OR u.email LIKE ? OR u.display_name LIKE ?)
        AND EXISTS (SELECT 1 FROM appointment_requests ap WHERE ap.patient_user_id=u.id
            AND ap.doctor_user_id=? AND ap.status IN ('pending','accepted'))
        GROUP BY u.id ORDER BY u.display_name COLLATE NOCASE""",(q.strip(),like,like,doctor["id"])).fetchall()
    conn.close();return [dict(r) for r in rows]

@router.get("/patients/{patient_id}/history")
def patient_history(patient_id: str,doctor=Depends(doctor_only)):
    if not doctor_has_patient_access(doctor["id"],patient_id):
        raise HTTPException(404,"Patient not found.")
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    patient=conn.execute("SELECT id,email,display_name FROM users WHERE id=? AND role='user'",(patient_id,)).fetchone();conn.close()
    if not patient: raise HTTPException(404,"Patient not found.")
    return {"patient":dict(patient),"records":list_history(patient_id)}

@router.get("/assessments/{assessment_id}")
def doctor_assessment(assessment_id: str,doctor=Depends(doctor_only)):
    if not doctor_has_assessment_access(doctor["id"],assessment_id):
        raise HTTPException(404,"Assessment record not found.")
    record=get_assessment(assessment_id)
    if not record: raise HTTPException(404,"Assessment record not found.")
    return record

@router.put("/assessments/{assessment_id}/note")
def save_note(assessment_id: str,payload: NoteInput,doctor=Depends(doctor_only)):
    if not doctor_has_assessment_access(doctor["id"],assessment_id):
        raise HTTPException(404,"Assessment record not found.")
    if not update_doctor_note(assessment_id,payload.note.strip()):
        raise HTTPException(404,"Assessment record not found.")
    return {"assessment_id":assessment_id,"doctor_note":payload.note.strip()}
