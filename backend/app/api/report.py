from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from backend.app.services.history_service import get_assessment, doctor_has_assessment_access
from backend.app.services.pdf_service import generate_care_advice_pdf
from backend.app.services.auth_service import get_current_user

router = APIRouter(prefix="/report", tags=["PDF Report"])

@router.get("/{assessment_id}/pdf")
def download_care_advice_pdf(assessment_id: str,user=Depends(get_current_user)):
    """
    Generates and downloads a Care Advice Report PDF on explicit user click.
    """
    record = get_assessment(assessment_id)
    if not record:
        raise HTTPException(status_code=404, detail="Assessment record not found.")
    if record["owner_user_id"] != user["id"] and not (
        user["role"]=="admin" or
        (user["role"]=="doctor" and doctor_has_assessment_access(user["id"],assessment_id))
    ):
        raise HTTPException(status_code=404,detail="Assessment record not found.")

    pdf_stream = generate_care_advice_pdf(record)
    safe_name = (record.get("patient_name") or "Patient").replace(" ", "_")
    filename = f"Care_Advice_Report_{safe_name}_{assessment_id[:8]}.pdf"

    return StreamingResponse(
        pdf_stream,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=\"{filename}\"",
            "Cache-Control": "no-cache"
        }
    )
