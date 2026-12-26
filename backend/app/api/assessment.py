import json
from typing import Optional, List
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi import Depends
from backend.app.services.auth_service import get_current_user
from backend.app.models.schemas import AssessmentResult, IntakeData
from backend.app.services.validation_service import validate_and_process_image
from backend.app.services.inference_service import run_assessment
from backend.app.services.history_service import save_assessment
from backend.app.services.lesion_service import analyze_lesions

router = APIRouter(prefix="/assess", tags=["Assessment"])

@router.post("", response_model=AssessmentResult)
async def assess_skin_image(
    image: UploadFile = File(...),
    patient_name: str = Form(..., description="Required patient name"),
    age_group: Optional[str] = Form(None),
    gender: Optional[str] = Form(None),
    symptoms: Optional[str] = Form("[]"),
    body_area: Optional[str] = Form(None),
    duration: Optional[str] = Form(None),
    recent_change: Optional[str] = Form(None),
    emergency_symptoms: Optional[str] = Form("[]"),
    image_type: str = Form("phone"),
    current_user=Depends(get_current_user)
):
    """
    Main assessment endpoint:
    1. Validates uploaded image format, dimensions, size, and decoding.
    2. Runs visual classification inference with calibrated confidence.
    3. Evaluates risk policy and red-flag emergency symptoms.
    4. Automatically saves record and image to local history.
    """
    if current_user["role"] != "user":
        raise HTTPException(status_code=403,detail="Only patient accounts can create assessments.")
    if not patient_name or patient_name.strip() == "":
        raise HTTPException(status_code=400, detail="Patient name is required for local record generation.")

    # Read image bytes
    try:
        file_bytes = await image.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read uploaded file: {e}")

    # Validate image
    pil_image, quality_info = validate_and_process_image(file_bytes, image.filename or "upload.jpg")

    # Parse intake JSON fields safely
    try:
        parsed_symptoms = json.loads(symptoms) if symptoms else []
    except Exception:
        parsed_symptoms = [s.strip() for s in symptoms.split(",") if s.strip()] if symptoms else []

    try:
        parsed_emergencies = json.loads(emergency_symptoms) if emergency_symptoms else []
    except Exception:
        parsed_emergencies = [s.strip() for s in emergency_symptoms.split(",") if s.strip()] if emergency_symptoms else []

    intake_data = {
        "patient_name": current_user["display_name"],
        "age_group": age_group,
        "gender": gender,
        "symptoms": parsed_symptoms,
        "body_area": body_area,
        "duration": duration,
        "recent_change": recent_change,
        "emergency_symptoms": parsed_emergencies
    }

    # Run inference & policy pipeline
    assessment_result = run_assessment(pil_image, quality_info, intake_data)
    if image_type not in {"phone", "dermoscopy"}:
        raise HTTPException(status_code=400, detail="Image type must be phone or dermoscopy.")
    assessment_result["lesion_analysis"] = analyze_lesions(
        pil_image, quality_info, image_type, assessment_result.get("predicted_class_id")
    )

    # Persist to local SQLite and images directory
    save_assessment(assessment_result, file_bytes, current_user["id"])

    return assessment_result
