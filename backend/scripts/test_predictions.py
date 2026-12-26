import sys
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from PIL import Image
from backend.app.services.inference_service import run_assessment, load_inference_artifacts

load_inference_artifacts()
with open(PROJECT_ROOT / "backend/artifacts/class_mapping.json") as f:
    classes = json.load(f)

print("=" * 65)
print("TESTING ADVANCED MODEL PREDICTIONS (PURE VISUAL)")
print("=" * 65)

correct_count = 0
total_count = 0

for c in classes:
    folder = c.get("folder", c["id"])
    p = PROJECT_ROOT / folder
    if p.exists():
        imgs = list(p.glob("*.jpg")) or list(p.glob("*.png")) or list(p.glob("*.jpeg"))
        if imgs:
            # Pick a sample
            test_img_path = imgs[min(6, len(imgs) - 1)]
            with Image.open(test_img_path) as img:
                res = run_assessment(img, {"is_blurry": False}, {"patient_name": "Test"})
            
            true_id = c["id"]
            pred_id = res["predicted_class_id"]
            conf = res["model_confidence"]
            probs = res["all_class_probabilities"]
            sorted_probs = sorted(probs.items(), key=lambda x: x[1], reverse=True)[:3]
            
            is_correct = (pred_id == true_id)
            if is_correct:
                correct_count += 1
            total_count += 1

            status = "CORRECT" if is_correct else "WRONG"
            print(f"{status:10s} | True: {true_id:28s} | Pred: {pred_id:28s} | Conf: {conf*100:4.1f}%")
            if not is_correct:
                print(f"            Top-3: {sorted_probs}")

print("-" * 65)
print(f"Sample Accuracy: {correct_count}/{total_count} ({correct_count/total_count*100:.1f}%)")
print("=" * 65)

# Specifically test the user's uploaded case (Acne_6.jpg)
print("\nSPECIFIC TEST ON USER CASE (Acne_6.jpg with Face / Head & Itching):")
with Image.open("acne/Acne_6.jpg") as img:
    user_intake = {
        "patient_name": "Nehal",
        "age_group": "18_29",
        "body_area": "Face / Head",
        "symptoms": ["itching", "pain"]
    }
    res_user = run_assessment(img, {"is_blurry": False}, user_intake)

print(f"Predicted Class:   {res_user['predicted_class_display']} ({res_user['predicted_class_id']})")
print(f"Model Confidence:  {res_user['model_confidence']*100:.1f}% ({res_user['confidence_label']})")
print(f"Risk Level:        {res_user['risk_level']}")
print(f"Top 3 Fused Probs: {sorted(res_user['all_class_probabilities'].items(), key=lambda x: x[1], reverse=True)[:3]}")
