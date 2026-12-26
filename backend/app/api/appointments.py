import sqlite3
import uuid
from datetime import datetime,timezone
from fastapi import APIRouter,Depends,HTTPException,Query
from pydantic import BaseModel,Field
from backend.app.services.auth_service import get_current_user
from backend.app.services.history_service import DB_PATH,find_assessment_owner

router=APIRouter(prefix="/appointments",tags=["Appointment requests"])

class AppointmentInput(BaseModel):
    doctor_user_id: str|None=None
    assessment_id: str|None=None
    preferred_time: str=Field(min_length=3,max_length=120)
    reason: str=Field(default="",max_length=2000)

class AppointmentDecision(BaseModel):
    status: str
    doctor_response: str=Field(default="",max_length=2000)

@router.get("/doctors")
def available_doctors(user=Depends(get_current_user)):
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    rows=conn.execute("SELECT id,display_name,email FROM users WHERE role='doctor' AND is_active=1 ORDER BY display_name").fetchall();conn.close()
    return [dict(r) for r in rows]

@router.post("")
def request_appointment(payload: AppointmentInput,user=Depends(get_current_user)):
    if user["role"]!="user": raise HTTPException(403,"Only patients can request appointments.")
    if payload.assessment_id and find_assessment_owner(payload.assessment_id)!=user["id"]:
        raise HTTPException(404,"Assessment record not found.")
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    if payload.doctor_user_id:
        doctor=conn.execute("SELECT id FROM users WHERE id=? AND role='doctor' AND is_active=1",(payload.doctor_user_id,)).fetchone()
        if not doctor: conn.close();raise HTTPException(404,"Doctor not found.")
    appt_id=str(uuid.uuid4()); now=datetime.now(timezone.utc).isoformat()
    conn.execute("""INSERT INTO appointment_requests(id,patient_user_id,doctor_user_id,assessment_id,preferred_time,reason,status,created_at,updated_at)
        VALUES(?,?,?,?,?,?,'pending',?,?)""",(appt_id,user["id"],payload.doctor_user_id,payload.assessment_id,payload.preferred_time.strip(),payload.reason.strip(),now,now))
    conn.commit();conn.close();return {"id":appt_id,"status":"pending","message":"Appointment request sent."}

@router.get("")
def my_appointments(user=Depends(get_current_user)):
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    if user["role"]=="user":
        rows=conn.execute("""SELECT a.*,d.display_name AS doctor_name,ass.predicted_class_display
            FROM appointment_requests a LEFT JOIN users d ON d.id=a.doctor_user_id
            LEFT JOIN assessments ass ON ass.id=a.assessment_id
            WHERE a.patient_user_id=? ORDER BY a.created_at DESC""",(user["id"],)).fetchall()
    elif user["role"]=="doctor":
        rows=conn.execute("""SELECT a.id,a.patient_user_id,a.doctor_user_id,
            CASE WHEN a.doctor_user_id=? AND a.status IN ('pending','accepted') THEN a.assessment_id ELSE NULL END AS assessment_id,
            a.preferred_time,a.reason,a.status,a.doctor_response,a.created_at,a.updated_at,
            p.display_name AS patient_name,p.email AS patient_email,d.display_name AS doctor_name,
            CASE WHEN a.doctor_user_id=? AND a.status IN ('pending','accepted') THEN ass.predicted_class_display ELSE NULL END AS predicted_class_display,
            CASE WHEN a.doctor_user_id=? AND a.status IN ('pending','accepted') THEN ass.model_confidence ELSE NULL END AS model_confidence
            FROM appointment_requests a JOIN users p ON p.id=a.patient_user_id LEFT JOIN users d ON d.id=a.doctor_user_id
            LEFT JOIN assessments ass ON ass.id=a.assessment_id
            WHERE a.doctor_user_id IS NULL OR a.doctor_user_id=? ORDER BY CASE a.status WHEN 'pending' THEN 0 ELSE 1 END,a.created_at DESC""",
            (user["id"],user["id"],user["id"],user["id"])).fetchall()
    else:
        rows=conn.execute("""SELECT a.*,p.display_name AS patient_name,p.email AS patient_email,d.display_name AS doctor_name,
            ass.predicted_class_display,ass.model_confidence
            FROM appointment_requests a JOIN users p ON p.id=a.patient_user_id LEFT JOIN users d ON d.id=a.doctor_user_id
            LEFT JOIN assessments ass ON ass.id=a.assessment_id ORDER BY a.created_at DESC""").fetchall()
    conn.close();return [dict(r) for r in rows]

@router.put("/{appointment_id}")
def decide_appointment(appointment_id: str,payload: AppointmentDecision,user=Depends(get_current_user)):
    if user["role"]!="doctor": raise HTTPException(403,"Doctor access required.")
    if payload.status not in {"accepted","declined"}: raise HTTPException(400,"Status must be accepted or declined.")
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    row=conn.execute("SELECT * FROM appointment_requests WHERE id=?",(appointment_id,)).fetchone()
    if not row: conn.close();raise HTTPException(404,"Appointment request not found.")
    if row["doctor_user_id"] not in (None,user["id"]): conn.close();raise HTTPException(404,"Appointment request not found.")
    if row["status"]!="pending": conn.close();raise HTTPException(409,"This appointment request has already been answered.")
    cur=conn.execute("""UPDATE appointment_requests SET doctor_user_id=?,status=?,doctor_response=?,updated_at=?
        WHERE id=? AND status='pending' AND (doctor_user_id IS NULL OR doctor_user_id=?)""",
        (user["id"],payload.status,payload.doctor_response.strip(),datetime.now(timezone.utc).isoformat(),appointment_id,user["id"]))
    conn.commit();changed=cur.rowcount;conn.close()
    if not changed: raise HTTPException(409,"Another doctor already answered this request.")
    return {"id":appointment_id,"status":payload.status}

@router.delete("/{appointment_id}")
def cancel_appointment(appointment_id: str,user=Depends(get_current_user)):
    conn=sqlite3.connect(DB_PATH)
    cur=conn.execute("UPDATE appointment_requests SET status='cancelled',updated_at=? WHERE id=? AND patient_user_id=? AND status='pending'",
        (datetime.now(timezone.utc).isoformat(),appointment_id,user["id"]))
    conn.commit();changed=cur.rowcount;conn.close()
    if not changed: raise HTTPException(404,"Pending appointment request not found.")
    return {"id":appointment_id,"status":"cancelled"}
