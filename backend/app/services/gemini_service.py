"""
Gemini Educational Assistant Service
Provides safe, contextual educational follow-up Q&A.
Enforces strict privacy boundaries:
- NEVER sends patient name or uploaded image.
- Strictly transmits only predicted class, confidence caveat, risk label, and non-identifying intake answers.
- Medical safety system prompt prevents diagnosing, prescribing, or contradicting safety policy.
- Provides comprehensive deterministic clinical fallbacks when key is missing, network is down, or quota is reached.
"""

import json
import httpx
from typing import List, Dict, Any, Optional
from backend.app.core.config import GEMINI_API_KEY
from backend.app.models.schemas import ChatMessage

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

SYSTEM_INSTRUCTION = """You are an educational dermatology assistant for a clinical AI demonstration project.
Your purpose is to explain dermatological concepts, clarify risk levels, and encourage timely consultation with qualified medical professionals.

STRICT CLINICAL SAFETY RULES:
1. DO NOT DIAGNOSE: Never state that the user definitely has a specific disease or condition. Frame all findings as "the visual pattern is consistent with..." or "this category commonly involves...".
2. NO PRESCRIPTIONS OR DRUG DOSAGES: Never prescribe medications, recommend specific antibiotic/steroid dosages, or suggest unverified home remedies.
3. EMPHASIZE UNCERTAINTY: Explicitly remind the user that AI image models can make errors and cannot replace physical dermoscopy or skin biopsy.
4. REPEAT EMERGENCY WARNINGS: If red-flag symptoms (difficulty breathing, face swelling, rapidly spreading redness with fever, eye involvement, or severe bleeding) are present, instruct the user to seek emergency medical care immediately.
5. CONCISE AND CAUTIOUS: Keep responses clear, medically accurate, respectful, and focused on patient safety.
6. DATA PRIVACY: You must never solicit personally identifiable information (PII) like names or addresses.
"""

# Deterministic educational fallback when Gemini API key is absent or unavailable
EDUCATIONAL_FALLBACK_GUIDANCE = {
    "skin_cancer": (
        "Educational Information: Suspicious skin lesions (such as potential melanoma, basal cell, or squamous cell carcinoma) "
        "must be evaluated in person by a certified dermatologist using dermoscopy and, if needed, a biopsy. "
        "Key clinical warning signs follow the ABCDE rule: Asymmetry, Border irregularity, Color variegation, "
        "Diameter > 6mm, and Evolving/changing size or appearance. Avoid picking, scratching, or delaying clinical evaluation."
    ),
    "cellulitis": (
        "Educational Information: Cellulitis is a bacterial skin infection of the deeper dermis and subcutaneous tissues. "
        "Common symptoms include localized warmth, intense redness, swelling, and tenderness. "
        "If redness spreads rapidly, or if you develop fever, chills, or red streaks, this is a medical emergency requiring "
        "urgent clinical evaluation and prescription antibiotics."
    ),
    "eczema": (
        "Educational Information: Atopic dermatitis (eczema) typically presents as dry, itchy, erythematous patches. "
        "General supportive self-care includes using fragrance-free moisturizers, lukewarm showers, and avoiding harsh soaps. "
        "A physician can prescribe appropriate topical anti-inflammatory treatments to control flare-ups."
    ),
    "psoriasis": (
        "Educational Information: Psoriasis is an autoimmune condition characterized by well-demarcated erythematous plaques "
        "with silvery scaling, often on elbows, knees, or scalp. Avoid scratching to prevent the Koebner phenomenon. "
        "A dermatologist can evaluate the type and severity to recommend topical, light, or systemic therapies."
    ),
    "herpes": (
        "Educational Information: Herpes simplex infections cause painful, grouped fluid-filled vesicles on an erythematous base. "
        "Keep the area clean and dry. Avoid touching lesions to prevent auto-inoculation or transmission. "
        "Antiviral medications prescribed by a clinician are most effective when started early in the outbreak."
    ),
    "impetigo": (
        "Educational Information: Impetigo is a contagious superficial bacterial infection characterized by honey-colored crusts. "
        "Wash hands frequently and avoid sharing towels. A clinician should evaluate for prescription topical or oral antibiotics."
    ),
    "acne": (
        "Educational Information: Acne vulgaris involves inflammation of pilosebaceous units. Gentle cleansing twice daily "
        "with non-comedogenic products is recommended. Avoid squeezing lesions to prevent scarring and secondary bacterial infection."
    ),
    "rosacea": (
        "Educational Information: Rosacea causes facial erythema, telangiectasias, and sometimes papulopustules. "
        "Common triggers include sun exposure, spicy foods, hot beverages, and alcohol. Daily broad-spectrum sunscreen is advised."
    ),
    "ringworm": (
        "Educational Information: Tinea (ringworm) is a superficial fungal infection producing an annular erythematous patch "
        "with a clear center and scaly border. A doctor can confirm fungal etiology and recommend appropriate antifungal therapy."
    ),
    "scabies": (
        "Educational Information: Scabies is an infestation by Sarcoptes scabiei mites causing intense nocturnal itching "
        "and characteristic burrows, especially in web spaces of fingers, wrists, and beltline. Requires prescription permethrin or ivermectin."
    ),
    "urticaria_hives": (
        "Educational Information: Urticaria manifests as pruritic, transient erythematous wheals. If accompanied by any difficulty "
        "breathing or swelling of lips/throat, seek emergency medical care immediately for potential anaphylaxis."
    ),
    "vitiligo": (
        "Educational Information: Vitiligo involves progressive autoimmune loss of skin pigmentation (melanocytes). "
        "Protect depigmented areas with high-SPF sunscreen. A dermatologist can advise on repigmentation therapies."
    ),
    "wrinkle": (
        "Educational Information: Wrinkles and skin aging are influenced by UV exposure, genetics, and chronological aging. "
        "Sun protection with daily broad-spectrum SPF 30+ and hydration are primary preventive measures."
    ),
    "dark_spots_or_hyperpigmentation": (
        "Educational Information: Hyperpigmentation can result from sun exposure, post-inflammatory changes, or melasma. "
        "Rigorous sun protection prevents darkening. A clinician should evaluate any new, changing, or irregular dark spot."
    ),
    "normal": (
        "Educational Information: The analyzed image exhibits visual characteristics consistent with healthy skin tissue. "
        "Continue routine sun protection, healthy skin hydration, and periodic self-examinations."
    ),
    "rashes": (
        "Educational Information: Cutaneous rashes can arise from contact dermatitis, viral exanthems, or allergic reactions. "
        "Note the onset, progression, and any new exposures (creams, medications, plants), and seek doctor evaluation."
    )
}

async def generate_assistant_response(
    message: str,
    history: List[ChatMessage],
    predicted_class: Optional[str] = None,
    confidence_label: Optional[str] = None,
    risk_level: Optional[str] = None,
    intake_summary: Optional[str] = None
) -> Dict[str, Any]:
    """
    Sends minimized, non-identifying context to Gemini API.
    Falls back gracefully to evidence-based clinical guidance if API key is absent, expired, or unreachable.
    """
    disclaimer = (
        "Educational guidance only. This assistant does not diagnose, prescribe, or replace an in-person medical evaluation."
    )

    # If Gemini API key is missing, return high-quality educational fallback
    if not GEMINI_API_KEY or GEMINI_API_KEY.strip() == "":
        norm_class = (predicted_class or "general").lower().replace(" ", "_")
        guidance = EDUCATIONAL_FALLBACK_GUIDANCE.get(
            norm_class,
            "Educational Information: Skin concerns should always be inspected in person by a certified clinician or dermatologist. "
            "Please share your symptoms, duration, and any recent changes with a doctor for an accurate diagnosis."
        )
        reply = (
            f"[Offline Educational Mode - Gemini API Key Not Configured]\n\n"
            f"{guidance}\n\n"
            f"Regarding your question ('{message}'):\n"
            f"- Risk Category: {risk_level or 'Not specified'}\n"
            f"- Prediction Confidence: {confidence_label or 'Uncertain'}\n"
            f"- Recommended Next Step: Consult a qualified dermatologist or general practitioner."
        )
        return {
            "reply": reply,
            "is_fallback": True,
            "disclaimer": disclaimer
        }

    # Construct minimized prompt context (NO PII, NO IMAGE)
    context_intro = (
        f"ASSESSMENT CONTEXT (Minimized):\n"
        f"- Predicted Pattern: {predicted_class or 'Unknown'}\n"
        f"- Model Confidence: {confidence_label or 'Uncertain'}\n"
        f"- Assigned Risk Level: {risk_level or 'Medium'}\n"
        f"- Clinical Intake Summary: {intake_summary or 'None provided'}\n\n"
        f"USER QUESTION: {message}"
    )

    contents = []
    # Add conversation history
    for msg in history[-6:]:  # Keep last 6 exchanges for context
        contents.append({
            "role": "user" if msg.role == "user" else "model",
            "parts": [{"text": msg.content}]
        })
    # Add current prompt
    contents.append({
        "role": "user",
        "parts": [{"text": context_intro}]
    })

    payload = {
        "system_instruction": {
            "parts": [{"text": SYSTEM_INSTRUCTION}]
        },
        "contents": contents,
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 600
        }
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{GEMINI_API_URL}?key={GEMINI_API_KEY}",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            if resp.status_code == 200:
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return {
                    "reply": text,
                    "is_fallback": False,
                    "disclaimer": disclaimer
                }
            else:
                print(f"Gemini API returned error HTTP {resp.status_code}: {resp.text}")
    except Exception as e:
        print(f"Gemini API request failed: {e}")

    # Fallback if request failed or timed out
    norm_class = (predicted_class or "general").lower().replace(" ", "_")
    guidance = EDUCATIONAL_FALLBACK_GUIDANCE.get(
        norm_class,
        "Educational Information: For any persistent, spreading, or uncomfortable skin change, consult a healthcare provider."
    )
    fallback_reply = (
        f"[Notice: Online AI assistant currently in safe fallback mode]\n\n"
        f"{guidance}\n\n"
        f"Regarding your query ('{message}'): Please have this lesion evaluated by a licensed dermatologist or medical practitioner."
    )

    return {
        "reply": fallback_reply,
        "is_fallback": True,
        "disclaimer": disclaimer
    }
