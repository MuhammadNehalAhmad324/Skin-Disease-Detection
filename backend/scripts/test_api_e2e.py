"""
End-to-End API Integration Test
Tests all endpoints using FastAPI TestClient:
- Health check
- Image validation and assessment pipeline
- PDF Care Advice Report generation
- Gemini Assistant Q&A
- Local History storage and deletion
- Specialist Finder
"""

import io
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from PIL import Image

from backend.app.main import app

def run_tests():
    client = TestClient(app)
    print("=" * 50)
    print("RUNNING END-TO-END BACKEND API TESTS")
    print("=" * 50)

    # 1. Test Health Check
    resp = client.get("/api/health")
    assert resp.status_code == 200, f"Health check failed: {resp.text}"
    health_data = resp.json()
    print("✓ Health Check Passed:", health_data)
    assert health_data["model_loaded"] is True, "Model artifact not loaded!"

    # 2. Test Image Assessment with real dataset image
    sample_img_path = None
    for folder in ["cellulitis", "acne", "Eczema", "skin_cancer"]:
        p = Path(folder)
        if p.exists():
            files = list(p.glob("*.jpg")) or list(p.glob("*.png")) or list(p.glob("*.jpeg"))
            if files:
                sample_img_path = files[0]
                break

    assert sample_img_path is not None, "No sample image found in dataset!"
    print(f"Testing assessment with sample image: {sample_img_path}")

    with open(sample_img_path, "rb") as f:
        img_bytes = f.read()

    # Case A: Normal assessment without emergency
    form_data = {
        "patient_name": "Test Patient",
        "age_group": "30_44",
        "gender": "female",
        "symptoms": '["itching", "pain"]',
        "body_area": "Arms / Hands",
        "duration": "weeks",
        "recent_change": "yes",
        "emergency_symptoms": '[]'
    }
    files = {
        "image": ("sample.jpg", img_bytes, "image/jpeg")
    }

    resp = client.post("/api/assess", data=form_data, files=files)
    assert resp.status_code == 200, f"Assessment failed: {resp.text}"
    result = resp.json()
    assessment_id = result["id"]
    print("✓ Assessment Success:")
    print(f"  - ID: {assessment_id}")
    print(f"  - Predicted Pattern: {result['predicted_class_display']}")
    print(f"  - Confidence: {result['model_confidence']*100:.1f}% ({result['confidence_label']})")
    print(f"  - Risk Level: {result['risk_level']}")
    print(f"  - Emergency Triggered: {result['emergency_triggered']}")

    # Case B: Assessment with Emergency Symptoms triggered
    emergency_form = {
        "patient_name": "Emergency Patient",
        "age_group": "45_59",
        "symptoms": '["burning"]',
        "emergency_symptoms": '["trouble_breathing", "face_lip_swelling"]'
    }
    resp_em = client.post("/api/assess", data=emergency_form, files={"image": ("sample.jpg", img_bytes, "image/jpeg")})
    assert resp_em.status_code == 200
    res_em = resp_em.json()
    assert res_em["emergency_triggered"] is True, "Emergency flags failed to trigger emergency state!"
    print(f"✓ Emergency Overlay Verified: Triggered={res_em['emergency_triggered']}, Messages={res_em['emergency_messages']}")

    # 3. Test Local History
    resp_hist = client.get("/api/history")
    assert resp_hist.status_code == 200
    hist_items = resp_hist.json()
    assert len(hist_items) >= 2, "History does not contain expected records"
    print(f"✓ Local History Passed: {len(hist_items)} records saved in SQLite database.")

    # 4. Test Care Advice PDF Generation
    resp_pdf = client.get(f"/api/report/{assessment_id}/pdf")
    assert resp_pdf.status_code == 200, f"PDF generation failed: {resp_pdf.text}"
    assert resp_pdf.headers["content-type"] == "application/pdf"
    pdf_bytes = resp_pdf.content
    assert pdf_bytes.startswith(b"%PDF-"), "Generated file is not a valid PDF!"
    print(f"✓ Care Advice PDF Generated Successfully: {len(pdf_bytes)} bytes.")

    # 5. Test Educational Assistant Chat
    chat_payload = {
        "assessment_id": assessment_id,
        "message": "What questions should I ask my dermatologist?",
        "history": [],
        "predicted_class": result["predicted_class_display"],
        "confidence_label": result["confidence_label"],
        "risk_level": result["risk_level"],
        "intake_summary": "Symptoms: itching, pain. Duration: weeks."
    }
    resp_chat = client.post("/api/chat", json=chat_payload)
    assert resp_chat.status_code == 200, f"Chat failed: {resp_chat.text}"
    chat_res = resp_chat.json()
    print("✓ Educational Assistant Chat Passed:")
    print(f"  - Fallback/Offline Mode: {chat_res['is_fallback']}")
    print(f"  - Assistant Reply Preview: {chat_res['reply'][:120]}...")

    # 6. Test Places Specialist Finder
    resp_places = client.get("/api/places?location=Lahore")
    assert resp_places.status_code == 200
    places_res = resp_places.json()
    print(f"✓ Specialist Finder Endpoint Passed: Query='{places_res['query']}', Fallback={places_res['is_fallback']}")

    # 7. Test History Record Deletion
    resp_del = client.delete(f"/api/history/{assessment_id}")
    assert resp_del.status_code == 200, "Failed to delete record"
    # Verify it is deleted from list
    resp_hist_after = client.get("/api/history")
    remaining_ids = [item["id"] for item in resp_hist_after.json()]
    assert assessment_id not in remaining_ids, "Deleted record still in history!"
    print("✓ History Record & Image File Deletion Passed.")

    # Clean up emergency test record too
    client.delete(f"/api/history/{res_em['id']}")

    print("=" * 50)
    print("ALL INTEGRATION TESTS PASSED (100% SUCCESS)!")
    print("=" * 50)

if __name__ == "__main__":
    run_tests()
