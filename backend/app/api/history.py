from typing import List
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from backend.app.models.schemas import HistoryRecordSummary
from backend.app.services.history_service import (list_history, get_assessment, delete_assessment,
    find_assessment_owner, doctor_has_assessment_access)
from backend.app.core.config import IMAGES_DIR
from backend.app.services.auth_service import get_current_user

router = APIRouter(prefix="/history", tags=["History"])

@router.get("", response_model=List[HistoryRecordSummary])
def get_all_history(user=Depends(get_current_user)):
    """Returns list of all saved assessments on this computer."""
    if user["role"] != "user": raise HTTPException(403,"Use the doctor dashboard to review patient records.")
    return list_history(user["id"])

@router.get("/{assessment_id}")
def get_history_detail(assessment_id: str,user=Depends(get_current_user)):
    """Retrieves full details of a single assessment record."""
    record = get_assessment(assessment_id)
    if not record:
        raise HTTPException(status_code=404, detail="Assessment record not found.")
    if record["owner_user_id"] != user["id"] and not (
        user["role"]=="admin" or
        (user["role"]=="doctor" and doctor_has_assessment_access(user["id"],assessment_id))
    ):
        raise HTTPException(status_code=404,detail="Assessment record not found.")
    return record

@router.delete("/{assessment_id}")
def delete_history_record(assessment_id: str,user=Depends(get_current_user)):
    """Permanently deletes an assessment record and its associated image from local storage."""
    if find_assessment_owner(assessment_id) != user["id"]:
        raise HTTPException(status_code=404,detail="Assessment record not found.")
    success = delete_assessment(assessment_id)
    if not success:
        raise HTTPException(status_code=404, detail="Assessment record not found or could not be deleted.")
    return {"status": "success", "message": "Record and image permanently deleted from local disk."}

@router.get("/images/{filename}")
def get_assessment_image(filename: str,user=Depends(get_current_user)):
    """Serves locally stored assessment skin photograph."""
    # Prevent path traversal
    safe_filename = Path(filename).name
    owner=find_assessment_owner(Path(safe_filename).stem)
    if not owner or (owner != user["id"] and not (
        user["role"]=="admin" or
        (user["role"]=="doctor" and doctor_has_assessment_access(user["id"],Path(safe_filename).stem))
    )):
        raise HTTPException(status_code=404,detail="Image not found.")
    img_path = IMAGES_DIR / safe_filename
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    return FileResponse(str(img_path), media_type="image/jpeg",headers={"Cache-Control":"private, no-store"})
