"""
Risk and Safety Policy Service
Implements:
- Class risk mapping (High, Medium, Low)
- Emergency red-flag symptom evaluation
- Tailored clinical care recommendations
- Low-confidence abstention policies
- Mandatory non-diagnosis and non-prescription disclaimers
"""

from typing import List, Dict, Any, Optional

CLASS_RISK_MAP = {
    # High Risk
    "skin_cancer": "High",
    "cellulitis": "High",
    # Medium Risk
    "herpes": "Medium",
    "impetigo": "Medium",
    "scabies": "Medium",
    "urticaria_hives": "Medium",
    "ringworm": "Medium",
    "psoriasis": "Medium",
    "eczema": "Medium",
    "rashes": "Medium",
    # Low Risk
    "acne": "Low",
    "rosacea": "Low",
    "vitiligo": "Low",
    "dark_spots_or_hyperpigmentation": "Low",
    "dark_spots or Hyperpigmentation": "Low",
    "wrinkle": "Low",
    "normal": "Low"
}

EMERGENCY_TRIGGER_DEFINITIONS = {
    "trouble_breathing": "Trouble breathing or shortness of breath",
    "face_lip_swelling": "Swelling of the face, lips, tongue, or throat",
    "rapid_spread_fever": "Rapidly spreading redness, heat, or streaks accompanied by fever",
    "rash_near_eyes": "Rash or lesions involving or immediately surrounding the eyes",
    "heavy_bleeding": "Heavy or persistent bleeding from the lesion"
}

STANDARD_DISCLAIMER = (
    "This application provides educational, informational assessment only and is NOT a medical diagnosis "
    "or prescription. Computer vision models can produce errors or misclassifications. Always seek an "
    "in-person evaluation from a licensed dermatologist or medical professional for health concerns."
)

def evaluate_risk(class_id: str) -> str:
    """Returns 'High', 'Medium', or 'Low' risk classification."""
    normalized_id = class_id.lower().replace(" ", "_")
    return CLASS_RISK_MAP.get(class_id, CLASS_RISK_MAP.get(normalized_id, "Medium"))

def evaluate_emergency_flags(emergency_symptoms: List[str]) -> Dict[str, Any]:
    """
    Checks for immediate red-flag emergency symptoms.
    Emergency status is independent of AI model prediction and overrides risk level visually.
    """
    triggered_messages = []
    if emergency_symptoms:
        for s in emergency_symptoms:
            key = s.strip().lower().replace(" ", "_").replace("-", "_")
            if key in EMERGENCY_TRIGGER_DEFINITIONS:
                triggered_messages.append(EMERGENCY_TRIGGER_DEFINITIONS[key])

    is_emergency = len(triggered_messages) > 0
    return {
        "emergency_triggered": is_emergency,
        "emergency_messages": triggered_messages,
        "emergency_banner": (
            "EMERGENCY MEDICAL WARNING: Red-flag symptoms reported. Seek emergency medical attention immediately. "
            "Go to the nearest emergency department or call emergency services now. Do not wait for an appointment."
            if is_emergency else None
        )
    }

def get_care_advice(
    risk_level: str,
    class_id: str,
    confidence: float,
    is_abstained: bool = False,
    is_emergency: bool = False
) -> str:
    """Provides structured, cautious care guidance based on policy."""
    if is_emergency:
        return (
            "SEEK EMERGENCY CARE IMMEDIATELY. You have indicated one or more critical warning symptoms "
            "(such as difficulty breathing, facial swelling, rapidly spreading redness with fever, eye involvement, "
            "or severe bleeding). Do not attempt home treatment or wait for a routine clinic appointment. "
            "Contact emergency medical services or go to the nearest emergency room immediately."
        )

    if is_abstained:
        return (
            "The model abstained from providing a definitive category assessment due to low prediction confidence "
            "or an unclear photo. Please do not rely on this result. We strongly recommend having the skin area "
            "examined by a healthcare professional in person. If you wish to retry, capture a well-lit, sharply "
            "focused, close-up photograph of the area."
        )

    if risk_level == "High":
        return (
            "PROMPT CLINICIAN REVIEW RECOMMENDED. This visual pattern aligns with conditions classified as High Risk "
            "(such as possible skin malignancy or cellulitis). These conditions require timely clinical inspection, "
            "dermoscopy, or biopsy by a dermatologist or urgent medical provider. Avoid scratching, picking, or "
            "applying unverified topical creams until medically evaluated."
        )
    elif risk_level == "Medium":
        return (
            "MEDICAL EVALUATION ENCOURAGED. This visual pattern corresponds to conditions classified as Medium Risk "
            "(such as eczema, psoriasis, impetigo, ringworm, or hives). A qualified clinician should assess the lesion "
            "to establish an accurate diagnosis and appropriate targeted therapy. Schedule an appointment with a doctor "
            "or dermatologist, especially if the rash is itchy, painful, spreading, or persistent."
        )
    else:  # Low
        return (
            "GENERAL EDUCATIONAL INFORMATION. This visual pattern matches conditions classified as Low Risk "
            "(such as acne, rosacea, mild hyperpigmentation, or benign skin variations). Please note that a low-risk "
            "classification does NOT guarantee the absence of serious skin disease. Maintain good skin hygiene, avoid "
            "aggressive scrubbing, and consult a doctor if the spot changes size, shape, color, or causes ongoing irritation."
        )
