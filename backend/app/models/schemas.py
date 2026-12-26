from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class IntakeData(BaseModel):
    patient_name: str = Field(..., description="Patient name (stored locally only, never transmitted to external APIs)")
    age_group: Optional[str] = Field(None, description="Age group (e.g. under_18, 18_29, 30_44, 45_59, 60_plus, prefer_not_to_say)")
    gender: Optional[str] = Field(None, description="Gender (e.g. male, female, other, prefer_not_to_say)")
    symptoms: List[str] = Field(default_factory=list, description="Reported symptoms")
    body_area: Optional[str] = Field(None, description="Body area of concern")
    duration: Optional[str] = Field(None, description="Duration of the lesion/rash")
    recent_change: Optional[str] = Field(None, description="Whether lesion changed or spread recently")
    emergency_symptoms: List[str] = Field(default_factory=list, description="Checked emergency red-flag symptoms")

class AssessmentResult(BaseModel):
    id: str
    patient_name: str
    predicted_class_id: str
    predicted_class_display: str
    model_confidence: float
    confidence_label: str
    risk_level: str  # "High", "Medium", "Low"
    is_abstained: bool
    abstention_reason: Optional[str] = None
    emergency_triggered: bool
    emergency_messages: List[str] = Field(default_factory=list)
    care_advice: str
    disclaimer: str
    image_url: str
    created_at: str
    all_class_probabilities: Dict[str, float] = Field(default_factory=dict)
    intake_data: IntakeData
    lesion_analysis: Dict[str, Any] = Field(default_factory=dict)

class ChatMessage(BaseModel):
    role: str  # "user" or "model"
    content: str

class ChatRequest(BaseModel):
    assessment_id: Optional[str] = None
    message: str
    history: List[ChatMessage] = Field(default_factory=list)
    # Minimized non-identifying context
    predicted_class: Optional[str] = None
    confidence_label: Optional[str] = None
    risk_level: Optional[str] = None
    intake_summary: Optional[str] = None

class ChatResponse(BaseModel):
    reply: str
    is_fallback: bool = False
    disclaimer: str

class PlaceItem(BaseModel):
    name: str
    rating: Optional[float] = None
    user_ratings_total: Optional[int] = None
    vicinity: Optional[str] = None
    place_id: Optional[str] = None
    open_now: Optional[bool] = None
    types: List[str] = Field(default_factory=list)
    maps_url: Optional[str] = None

class PlacesResponse(BaseModel):
    results: List[PlaceItem]
    query: str
    disclaimer: str
    attribution: str
    is_fallback: bool = False
    search_url: str

class HistoryRecordSummary(BaseModel):
    id: str
    patient_name: str
    predicted_class_display: str
    risk_level: str
    emergency_triggered: bool
    model_confidence: float
    image_filename: str
    created_at: str
    image_url: str
    doctor_note: str = ""
    lesion_analysis: Dict[str, Any] = Field(default_factory=dict)
