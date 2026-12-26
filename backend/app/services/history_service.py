"""
Local Assessment History Service
Persists assessment metadata and uploaded images locally in SQLite and file storage.
Supports viewing, retrieving, and per-record deletion.
"""

import os
import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from backend.app.core.config import DATA_DIR, IMAGES_DIR

DB_PATH = DATA_DIR / "history.db"

def init_db():
    """Initializes SQLite history schema."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL,
        password_hash TEXT NOT NULL, role TEXT NOT NULL,
        is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
    )""")
    role_sql=cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'").fetchone()[0].lower()
    if "check(role in ('user','doctor'))" in role_sql:
        cursor.execute("""CREATE TABLE users_new (
            id TEXT PRIMARY KEY,email TEXT NOT NULL UNIQUE,display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,role TEXT NOT NULL,is_active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL
        )""")
        cursor.execute("INSERT INTO users_new SELECT id,email,display_name,password_hash,role,is_active,created_at FROM users")
        cursor.execute("DROP TABLE users")
        cursor.execute("ALTER TABLE users_new RENAME TO users")
    cursor.execute("""CREATE TABLE IF NOT EXISTS sessions (
        token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        expires_at TEXT NOT NULL, created_at TEXT NOT NULL
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS appointment_requests (
        id TEXT PRIMARY KEY,
        patient_user_id TEXT NOT NULL REFERENCES users(id),
        doctor_user_id TEXT REFERENCES users(id),
        assessment_id TEXT REFERENCES assessments(id),
        preferred_time TEXT NOT NULL,
        reason TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','declined','cancelled')),
        doctor_response TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            id TEXT PRIMARY KEY,
            patient_name TEXT NOT NULL,
            age_group TEXT,
            gender TEXT,
            symptoms TEXT,
            body_area TEXT,
            duration TEXT,
            recent_change TEXT,
            emergency_symptoms TEXT,
            predicted_class_id TEXT NOT NULL,
            predicted_class_display TEXT NOT NULL,
            model_confidence REAL NOT NULL,
            confidence_label TEXT NOT NULL,
            risk_level TEXT NOT NULL,
            is_abstained INTEGER NOT NULL,
            abstention_reason TEXT,
            emergency_triggered INTEGER NOT NULL,
            emergency_messages TEXT,
            care_advice TEXT NOT NULL,
            disclaimer TEXT NOT NULL,
            image_filename TEXT NOT NULL,
            all_class_probabilities TEXT,
            created_at TEXT NOT NULL,
            owner_user_id TEXT REFERENCES users(id),
            doctor_note TEXT NOT NULL DEFAULT '',
            lesion_analysis TEXT NOT NULL DEFAULT '{}'
        )
    """)
    columns={row[1] for row in cursor.execute("PRAGMA table_info(assessments)").fetchall()}
    for name, definition in (("owner_user_id", "TEXT REFERENCES users(id)"), ("doctor_note", "TEXT NOT NULL DEFAULT ''"), ("lesion_analysis", "TEXT NOT NULL DEFAULT '{}'")):
        if name not in columns:
            cursor.execute(f"ALTER TABLE assessments ADD COLUMN {name} {definition}")
    cursor.execute("""INSERT OR IGNORE INTO users(id,email,display_name,password_hash,role,is_active,created_at)
        VALUES('legacy-imported','legacy-imported@local.invalid','Legacy imported records','disabled','user',0,?)""", (datetime.now().isoformat(),))
    cursor.execute("UPDATE assessments SET owner_user_id='legacy-imported' WHERE owner_user_id IS NULL")
    conn.commit()
    conn.close()

# Auto-initialize database
init_db()

def save_assessment(assessment_data: Dict[str, Any], image_bytes: bytes, owner_user_id: str) -> str:
    """Saves assessment record to database and stores image in history_images."""
    record_id = assessment_data.get("id") or str(uuid.uuid4())
    img_filename = f"{record_id}.jpg"
    img_filepath = IMAGES_DIR / img_filename

    # Save image file to local storage
    with open(img_filepath, "wb") as f:
        f.write(image_bytes)

    intake = assessment_data.get("intake_data", {})
    created_at = assessment_data.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO assessments (
            id, patient_name, age_group, gender, symptoms, body_area, duration, recent_change,
            emergency_symptoms, predicted_class_id, predicted_class_display, model_confidence,
            confidence_label, risk_level, is_abstained, abstention_reason, emergency_triggered,
            emergency_messages, care_advice, disclaimer, image_filename, all_class_probabilities, created_at,
            owner_user_id, lesion_analysis
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        record_id,
        intake.get("patient_name", "Anonymous"),
        intake.get("age_group"),
        intake.get("gender"),
        json.dumps(intake.get("symptoms", [])),
        intake.get("body_area"),
        intake.get("duration"),
        intake.get("recent_change"),
        json.dumps(intake.get("emergency_symptoms", [])),
        assessment_data.get("predicted_class_id", ""),
        assessment_data.get("predicted_class_display", ""),
        float(assessment_data.get("model_confidence", 0.0)),
        assessment_data.get("confidence_label", "Moderate Confidence"),
        assessment_data.get("risk_level", "Medium"),
        1 if assessment_data.get("is_abstained", False) else 0,
        assessment_data.get("abstention_reason"),
        1 if assessment_data.get("emergency_triggered", False) else 0,
        json.dumps(assessment_data.get("emergency_messages", [])),
        assessment_data.get("care_advice", ""),
        assessment_data.get("disclaimer", ""),
        img_filename,
        json.dumps(assessment_data.get("all_class_probabilities", {})),
        created_at,
        owner_user_id,
        json.dumps(assessment_data.get("lesion_analysis", {}))
    ))
    conn.commit()
    conn.close()

    return record_id

def list_history(user_id: str, is_doctor: bool = False) -> List[Dict[str, Any]]:
    """Lists one patient's records, or all records for a doctor."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.id, a.patient_name, a.predicted_class_display, a.risk_level, a.emergency_triggered,
               a.model_confidence, a.image_filename, a.created_at, a.lesion_analysis, a.doctor_note,
               a.owner_user_id, u.email, u.display_name
        FROM assessments a LEFT JOIN users u ON u.id=a.owner_user_id
        WHERE (?=1 OR a.owner_user_id=?)
        ORDER BY a.created_at DESC
    """, (1 if is_doctor else 0, user_id))
    rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        results.append({
            "id": r[0],
            "patient_name": r[1],
            "predicted_class_display": r[2],
            "risk_level": r[3],
            "emergency_triggered": bool(r[4]),
            "model_confidence": r[5],
            "image_filename": r[6],
            "image_url": f"/api/history/images/{r[6]}",
            "created_at": r[7],
            "lesion_analysis": json.loads(r[8] or "{}"),
            "doctor_note": r[9] or "",
            "owner_user_id": r[10],
            "owner_email": r[11],
            "owner_display_name": r[12]
        })
    return results

def list_admin_records(search: str="") -> List[Dict[str, Any]]:
    conn=sqlite3.connect(DB_PATH);conn.row_factory=sqlite3.Row
    needle=f"%{search.strip()}%"
    rows=conn.execute("""SELECT a.id,a.patient_name,a.predicted_class_display,a.model_confidence,a.risk_level,
        a.image_filename,a.created_at,a.owner_user_id,a.doctor_note,u.email AS owner_email,u.display_name AS owner_display_name
        FROM assessments a LEFT JOIN users u ON u.id=a.owner_user_id
        WHERE ?='' OR a.patient_name LIKE ? OR u.email LIKE ? OR u.display_name LIKE ? OR a.predicted_class_display LIKE ?
        ORDER BY a.created_at DESC""",(search.strip(),needle,needle,needle,needle)).fetchall();conn.close()
    return [{**dict(row),"image_url":f"/api/history/images/{row['image_filename']}"} for row in rows]

def get_assessment(assessment_id: str) -> Optional[Dict[str, Any]]:
    """Retrieves full assessment record by ID."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM assessments WHERE id = ?", (assessment_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "id": row[0],
        "patient_name": row[1],
        "intake_data": {
            "patient_name": row[1],
            "age_group": row[2],
            "gender": row[3],
            "symptoms": json.loads(row[4]) if row[4] else [],
            "body_area": row[5],
            "duration": row[6],
            "recent_change": row[7],
            "emergency_symptoms": json.loads(row[8]) if row[8] else []
        },
        "predicted_class_id": row[9],
        "predicted_class_display": row[10],
        "model_confidence": row[11],
        "confidence_label": row[12],
        "risk_level": row[13],
        "is_abstained": bool(row[14]),
        "abstention_reason": row[15],
        "emergency_triggered": bool(row[16]),
        "emergency_messages": json.loads(row[17]) if row[17] else [],
        "care_advice": row[18],
        "disclaimer": row[19],
        "image_filename": row[20],
        "image_url": f"/api/history/images/{row[20]}",
        "all_class_probabilities": json.loads(row[21]) if row[21] else {},
        "created_at": row[22],
        "owner_user_id": row[23],
        "doctor_note": row[24] or "",
        "lesion_analysis": json.loads(row[25] or "{}")
    }

def update_doctor_note(assessment_id: str, note: str) -> bool:
    conn=sqlite3.connect(DB_PATH);cur=conn.cursor()
    cur.execute("UPDATE assessments SET doctor_note=? WHERE id=?", (note, assessment_id))
    found=cur.rowcount>0;conn.commit();conn.close();return found

def find_assessment_owner(assessment_id: str) -> Optional[str]:
    conn=sqlite3.connect(DB_PATH);cur=conn.cursor()
    cur.execute("SELECT owner_user_id FROM assessments WHERE id=?",(assessment_id,));row=cur.fetchone();conn.close()
    return row[0] if row else None

def doctor_has_patient_access(doctor_id: str, patient_id: str) -> bool:
    """A doctor can access a patient's records only while they have a live appointment relationship."""
    conn=sqlite3.connect(DB_PATH);cur=conn.cursor()
    row=cur.execute("""SELECT 1 FROM appointment_requests
        WHERE doctor_user_id=? AND patient_user_id=? AND status IN ('pending','accepted') LIMIT 1""",
        (doctor_id,patient_id)).fetchone()
    conn.close()
    return row is not None

def doctor_has_assessment_access(doctor_id: str, assessment_id: str) -> bool:
    """Checks appointment authorization against the assessment owner on every record access."""
    conn=sqlite3.connect(DB_PATH);cur=conn.cursor()
    row=cur.execute("""SELECT 1 FROM assessments a JOIN appointment_requests ap
        ON ap.patient_user_id=a.owner_user_id
        WHERE a.id=? AND ap.doctor_user_id=? AND ap.status IN ('pending','accepted') LIMIT 1""",
        (assessment_id,doctor_id)).fetchone()
    conn.close()
    return row is not None

def delete_assessment(assessment_id: str) -> bool:
    """Deletes assessment record and removes corresponding image from disk."""
    record = get_assessment(assessment_id)
    if not record:
        return False

    # Remove image file
    img_path = IMAGES_DIR / record["image_filename"]
    if img_path.exists():
        try:
            os.remove(img_path)
        except Exception as e:
            print(f"Warning: could not delete image file {img_path}: {e}")

    # Remove DB row
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM assessments WHERE id = ?", (assessment_id,))
    conn.commit()
    conn.close()
    return True
