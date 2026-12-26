from fastapi import APIRouter, Depends, HTTPException
from backend.app.models.schemas import ChatRequest, ChatResponse
from backend.app.services.gemini_service import generate_assistant_response
from backend.app.services.auth_service import get_current_user
from backend.app.services.history_service import find_assessment_owner, doctor_has_assessment_access

router = APIRouter(prefix="/chat", tags=["Assistant"])

@router.post("", response_model=ChatResponse)
async def chat_with_assistant(request: ChatRequest,user=Depends(get_current_user)):
    """
    Proxies approved text-only follow-up questions to Gemini.
    Strictly excludes patient name and photo bytes to ensure patient privacy.
    """
    if request.assessment_id:
        owner=find_assessment_owner(request.assessment_id)
        if not owner or (owner != user["id"] and not (
            user["role"]=="admin" or
            (user["role"]=="doctor" and doctor_has_assessment_access(user["id"],request.assessment_id))
        )):
            raise HTTPException(status_code=404,detail="Assessment record not found.")
    res = await generate_assistant_response(
        message=request.message,
        history=request.history,
        predicted_class=request.predicted_class,
        confidence_label=request.confidence_label,
        risk_level=request.risk_level,
        intake_summary=request.intake_summary
    )
    return ChatResponse(**res)
