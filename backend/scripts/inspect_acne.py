import sys
import joblib
import json
import numpy as np
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.scripts.train_baseline import extract_features

clf = joblib.load('backend/artifacts/baseline_classifier.joblib')
feat = extract_features('acne/Acne_6.jpg').reshape(1, -1)
probs = clf.predict_proba(feat)[0]

with open('backend/artifacts/class_mapping.json') as f:
    classes = json.load(f)

print("Predictions for Acne_6.jpg:")
sorted_indices = np.argsort(probs)[::-1]
for idx in sorted_indices:
    c = classes[idx]
    print(f"  {c['id']:32s}: {probs[idx]*100:5.2f}%")
