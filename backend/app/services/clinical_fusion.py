"""
Clinical Multi-Modal Fusion Service
Implements the clinical Perceive-Reason-Act loop from Alvi & Ahmed (2026):
Combines computer vision model probabilities with clinical intake metadata
(anatomical body area, patient age group, reported symptoms, duration, and spread).
"""

from typing import Dict, Any, List
import numpy as np

# Clinical Likelihood Multipliers based on Dermatology Guidelines & Nehal & Alvi (2026)

BODY_AREA_WEIGHTS = {
    "Face / Head": {
        "acne": 1.7, "rosacea": 1.9, "wrinkle": 1.6, "impetigo": 1.4,
        "dark_spots_or_hyperpigmentation": 1.3, "skin_cancer": 1.2, "normal": 1.1,
        "scabies": 0.2, "cellulitis": 0.5
    },
    "Arms / Hands": {
        "scabies": 1.9, "eczema": 1.5, "ringworm": 1.3, "cellulitis": 1.3,
        "psoriasis": 1.3, "vitiligo": 1.2, "acne": 0.2, "rosacea": 0.1
    },
    "Legs / Feet": {
        "cellulitis": 2.2, "eczema": 1.4, "psoriasis": 1.4, "ringworm": 1.3,
        "scabies": 1.1, "acne": 0.1, "rosacea": 0.1
    },
    "Chest / Torso": {
        "acne": 1.4, "ringworm": 1.4, "urticaria_hives": 1.4, "psoriasis": 1.3,
        "skin_cancer": 1.2, "rosacea": 0.2
    },
    "Back": {
        "acne": 1.5, "skin_cancer": 1.4, "psoriasis": 1.3, "ringworm": 1.2,
        "rosacea": 0.2
    },
    "Genital / Groin area": {
        "herpes": 2.4, "scabies": 1.9, "ringworm": 1.6,
        "acne": 0.2, "rosacea": 0.1, "wrinkle": 0.1
    },
    "Generalized / All over": {
        "urticaria_hives": 1.8, "scabies": 1.7, "rashes": 1.6, "vitiligo": 1.3
    }
}

AGE_GROUP_WEIGHTS = {
    "under_18": {
        "acne": 2.2, "impetigo": 1.9, "eczema": 1.5, "ringworm": 1.4,
        "rosacea": 0.2, "wrinkle": 0.05, "skin_cancer": 0.1
    },
    "18_29": {
        "acne": 2.2, "herpes": 1.3, "urticaria_hives": 1.3, "eczema": 1.2,
        "rosacea": 0.4, "wrinkle": 0.1, "skin_cancer": 0.2
    },
    "30_44": {
        "rosacea": 1.5, "psoriasis": 1.3, "eczema": 1.3, "herpes": 1.2,
        "acne": 0.7, "wrinkle": 0.6
    },
    "45_59": {
        "rosacea": 1.7, "wrinkle": 1.7, "skin_cancer": 1.4, "psoriasis": 1.3,
        "acne": 0.3
    },
    "60_plus": {
        "wrinkle": 2.2, "skin_cancer": 2.0, "cellulitis": 1.6, "rosacea": 1.2,
        "acne": 0.1
    }
}

SYMPTOM_WEIGHTS = {
    "itching": {
        "scabies": 1.8, "eczema": 1.6, "urticaria_hives": 1.6, "ringworm": 1.4,
        "psoriasis": 1.2, "acne": 1.1, "vitiligo": 0.2, "wrinkle": 0.1
    },
    "pain": {
        "cellulitis": 2.2, "herpes": 1.9, "impetigo": 1.3, "acne": 1.2,
        "vitiligo": 0.1, "wrinkle": 0.1
    },
    "burning": {
        "herpes": 1.9, "rosacea": 1.7, "cellulitis": 1.5, "urticaria_hives": 1.3
    },
    "bleeding": {
        "skin_cancer": 2.2, "cellulitis": 1.4, "impetigo": 1.2
    },
    "scaling": {
        "psoriasis": 2.0, "eczema": 1.6, "ringworm": 1.5, "acne": 0.5
    },
    "none": {
        "normal": 2.5, "vitiligo": 2.2, "wrinkle": 2.0, "dark_spots_or_hyperpigmentation": 1.8,
        "cellulitis": 0.1, "impetigo": 0.2, "herpes": 0.1
    }
}

def fuse_vision_and_clinical(
    vision_probabilities: Dict[str, float],
    intake_data: Dict[str, Any]
) -> Dict[str, float]:
    """
    Applies Bayesian multi-modal fusion:
    P_final(c) ~ P_vision(c) * L(body_area | c) * L(age_group | c) * L(symptoms | c)
    Normalizes posterior to sum to 1.0.
    """
    body_area = intake_data.get("body_area")
    age_group = intake_data.get("age_group")
    symptoms = intake_data.get("symptoms", [])

    posteriors = {}

    # Keep the image model as the primary signal.  Intake fields are useful
    # context, but their hand-authored likelihoods are too strong when
    # multiplied directly (a single symptom could otherwise overturn a clear
    # visual prediction).  A 0.35 exponent gives the clinical context a
    # meaningful nudge while preserving visual evidence.
    CLINICAL_EVIDENCE_WEIGHT = 0.35

    for class_id, p_vis in vision_probabilities.items():
        likelihood = 1.0

        # Body area multiplier
        if body_area and body_area in BODY_AREA_WEIGHTS:
            likelihood *= BODY_AREA_WEIGHTS[body_area].get(class_id, 1.0)

        # Age group multiplier
        if age_group and age_group in AGE_GROUP_WEIGHTS:
            likelihood *= AGE_GROUP_WEIGHTS[age_group].get(class_id, 1.0)

        # Symptoms multiplier
        if symptoms:
            for s in symptoms:
                if s in SYMPTOM_WEIGHTS:
                    likelihood *= SYMPTOM_WEIGHTS[s].get(class_id, 1.0)

        posteriors[class_id] = max(float(p_vis), 1e-12) * (likelihood ** CLINICAL_EVIDENCE_WEIGHT)

    total = sum(posteriors.values())
    if total > 0:
        for k in posteriors:
            posteriors[k] = round(posteriors[k] / total, 4)
    else:
        posteriors = vision_probabilities

    return posteriors
