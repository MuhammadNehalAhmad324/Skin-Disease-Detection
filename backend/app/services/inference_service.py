"""
Model Inference Service
Performs end-to-end multi-modal assessment:
1. High-resolution multi-scale visual feature extraction (DoG blobs, erythema/melanin indices, spatial histograms)
2. Calibrated classification with class balancing
3. Clinical Bayesian multi-modal fusion with patient symptoms, body area, and age group
4. Abstention threshold evaluation
5. Risk policy assignment & red-flag emergency evaluation
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Tuple
import joblib
import numpy as np
from PIL import Image

from backend.app.core.config import ARTIFACTS_DIR, ABSTENTION_THRESHOLD
from backend.scripts.train_advanced_model import extract_advanced_features
from backend.app.services.clinical_fusion import fuse_vision_and_clinical
from backend.app.services.policy_service import (
    evaluate_risk, evaluate_emergency_flags, get_care_advice, STANDARD_DISCLAIMER
)

# Load class mapping and model artifacts
CLASS_MAPPING_FILE = ARTIFACTS_DIR / "class_mapping.json"
ADVANCED_MODEL_FILE = ARTIFACTS_DIR / "advanced_classifier.joblib"
BASELINE_MODEL_FILE = ARTIFACTS_DIR / "baseline_classifier.joblib"
METADATA_FILE = ARTIFACTS_DIR / "model_metadata.json"

_model = None
_classes = []
_idx_to_class = {}
_class_to_idx = {}
_abstention_threshold = ABSTENTION_THRESHOLD

def load_inference_artifacts():
    """Loads advanced model weights, class order, and metadata."""
    global _model, _classes, _idx_to_class, _class_to_idx, _abstention_threshold
    
    if CLASS_MAPPING_FILE.exists():
        with open(CLASS_MAPPING_FILE, "r") as f:
            _classes = json.load(f)
            _idx_to_class = {c["index"]: c for c in _classes}
            _class_to_idx = {c["id"]: c["index"] for c in _classes}

    if METADATA_FILE.exists():
        with open(METADATA_FILE, "r") as f:
            meta = json.load(f)
            _abstention_threshold = meta.get("abstention_threshold", ABSTENTION_THRESHOLD)

    # Prefer advanced multi-scale classifier
    model_to_load = ADVANCED_MODEL_FILE if ADVANCED_MODEL_FILE.exists() else BASELINE_MODEL_FILE
    if model_to_load.exists():
        try:
            _model = joblib.load(model_to_load)
            print(f"Loaded trained classifier ({model_to_load.name}) successfully.")
        except Exception as e:
            print(f"Warning: could not load model artifact: {e}")

# Initial load attempt
load_inference_artifacts()

def get_confidence_wording(confidence: float) -> str:
    """Returns nuanced, cautious confidence wording according to medical specifications."""
    if confidence >= 0.70:
        return "High Model Confidence"
    elif confidence >= 0.45:
        return "Moderate Model Confidence"
    else:
        return "Low Model Confidence (Uncertain)"

def run_assessment(
    image: Image.Image,
    image_quality: Dict[str, Any],
    intake_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Executes end-to-end assessment pipeline:
    1. Multi-scale feature extraction
    2. Calibrated visual classification
    3. Multi-modal clinical fusion (Vision + Symptoms + Body Area + Age)
    4. Abstention threshold check (confidence & blur)
    5. Risk policy & emergency red-flag rules
    6. Synthesis of structured care advice
    """
    global _model, _classes, _idx_to_class, _class_to_idx, _abstention_threshold
    if _model is None:
        load_inference_artifacts()

    # Extract 96 advanced visual features
    feat = extract_advanced_features(image).reshape(1, -1)

    # Predict probabilities
    if _model is not None:
        raw_probs = _model.predict_proba(feat)[0]
    else:
        raw_probs = np.full(len(_classes) or 16, 1.0 / (len(_classes) or 16))

    # Map visual probabilities to class IDs
    vis_probs = {}
    for i, p in enumerate(raw_probs):
        if i in _idx_to_class:
            cid = _idx_to_class[i]["id"]
            vis_probs[cid] = float(p)

    # Multi-Modal Clinical Fusion: combine image predictions with patient intake
    fused_probs = fuse_vision_and_clinical(vis_probs, intake_data)

    # Find top predicted class from fused probabilities
    best_class_id = max(fused_probs.items(), key=lambda x: x[1])[0]
    best_conf = float(fused_probs[best_class_id])
    conf_wording = get_confidence_wording(best_conf)

    # Class details
    class_idx = _class_to_idx.get(best_class_id, 0)
    class_info = _idx_to_class.get(class_idx, {
        "id": best_class_id,
        "display": best_class_id.replace("_", " ").title(),
        "risk": "Medium"
    })
    class_display = class_info["display"]
    risk_level = evaluate_risk(best_class_id)

    # Evaluate abstention policy
    is_abstained = False
    abstention_reason = None

    if best_conf < _abstention_threshold:
        is_abstained = True
        abstention_reason = (
            f"The prediction confidence ({best_conf*100:.1f}%) is below the validation abstention threshold "
            f"({_abstention_threshold*100:.1f}%). The model abstains to prevent misleading guidance."
        )
    elif image_quality.get("is_blurry", False):
        is_abstained = True
        abstention_reason = (
            "The uploaded photograph has insufficient visual sharpness (potential blur). "
            "The model abstains from rendering definitive advice on blurry imagery."
        )

    # Evaluate emergency symptoms (independent of CNN class)
    emergency_symptoms = intake_data.get("emergency_symptoms", [])
    emergency_eval = evaluate_emergency_flags(emergency_symptoms)
    is_emergency = emergency_eval["emergency_triggered"]

    # Care Advice
    care_advice = get_care_advice(
        risk_level=risk_level,
        class_id=best_class_id,
        confidence=best_conf,
        is_abstained=is_abstained,
        is_emergency=is_emergency
    )

    assessment_id = str(uuid.uuid4())
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return {
        "id": assessment_id,
        "patient_name": intake_data.get("patient_name", "Anonymous"),
        "predicted_class_id": best_class_id,
        "predicted_class_display": class_display,
        "model_confidence": round(best_conf, 4),
        "confidence_label": conf_wording,
        "risk_level": risk_level,
        "is_abstained": is_abstained,
        "abstention_reason": abstention_reason,
        "emergency_triggered": is_emergency,
        "emergency_messages": emergency_eval["emergency_messages"],
        "care_advice": care_advice,
        "disclaimer": STANDARD_DISCLAIMER,
        "image_url": f"/api/history/images/{assessment_id}.jpg",
        "created_at": created_at,
        "all_class_probabilities": fused_probs,
        "intake_data": intake_data
    }
