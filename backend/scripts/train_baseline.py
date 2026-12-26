"""
Baseline Model Trainer & Evaluator
Trains a visual feature classifier (Color, Texture, Edge, Morphology) on the audited 70% train split,
calibrates confidence probabilities, benchmarks on 15% validation and 15% test splits,
computes ECE, confusion matrix, high-risk class recall (skin_cancer, cellulitis),
selects optimal abstention threshold, and exports model artifacts.
"""

import os
import sys
import json
import time
import joblib
from pathlib import Path
import numpy as np
from PIL import Image, ImageStat, ImageFilter
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, precision_recall_fscore_support

def compute_ece(probs, labels, n_bins=10):
    """Computes Expected Calibration Error (ECE)."""
    bin_boundaries = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    confidences = np.max(probs, axis=1)
    predictions = np.argmax(probs, axis=1)
    accuracies = (predictions == labels)
    
    total_samples = len(labels)
    for i in range(n_bins):
        bin_lower = bin_boundaries[i]
        bin_upper = bin_boundaries[i + 1]
        in_bin = (confidences > bin_lower) & (confidences <= bin_upper)
        prop_in_bin = np.mean(in_bin)
        if prop_in_bin > 0:
            accuracy_in_bin = np.mean(accuracies[in_bin])
            avg_confidence_in_bin = np.mean(confidences[in_bin])
            ece += np.abs(avg_confidence_in_bin - accuracy_in_bin) * prop_in_bin
    return float(ece)

def extract_features(img_path):
    """
    Extracts dermatologically meaningful features:
    - RGB & HSV color moments (mean, std, skewness)
    - Texture / sharpness (Laplacian variance, edge magnitude)
    - Color distribution histograms
    - Lesion contrast
    """
    try:
        with Image.open(img_path) as orig:
            img = orig.convert("RGB").resize((128, 128), Image.Resampling.BILINEAR)
    except Exception:
        # Return zeros if corrupt
        return np.zeros(64, dtype=np.float32)

    arr = np.array(img, dtype=np.float32) / 255.0  # 128x128x3

    # 1. RGB statistics
    mean_rgb = np.mean(arr, axis=(0, 1))
    std_rgb = np.std(arr, axis=(0, 1))
    
    # 2. HSV conversion
    hsv_img = img.convert("HSV")
    hsv_arr = np.array(hsv_img, dtype=np.float32) / 255.0
    mean_hsv = np.mean(hsv_arr, axis=(0, 1))
    std_hsv = np.std(hsv_arr, axis=(0, 1))

    # 3. Grayscale & Texture / Edges
    gray = img.convert("L")
    gray_arr = np.array(gray, dtype=np.float32)
    edges = gray.filter(ImageFilter.FIND_EDGES)
    edge_arr = np.array(edges, dtype=np.float32)
    edge_mean = np.mean(edge_arr)
    edge_std = np.std(edge_arr)
    
    # Laplacian variance (sharpness/blur)
    laplacian = np.array(gray.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0])), dtype=np.float32)
    lap_var = np.var(laplacian)

    # 4. Color Histograms (10 bins per channel in RGB)
    r_hist, _ = np.histogram(arr[:, :, 0], bins=10, range=(0, 1), density=True)
    g_hist, _ = np.histogram(arr[:, :, 1], bins=10, range=(0, 1), density=True)
    b_hist, _ = np.histogram(arr[:, :, 2], bins=10, range=(0, 1), density=True)

    # 5. Central vs Peripheral Contrast (dermatology lesion center vs surrounding skin)
    h, w, _ = arr.shape
    ch, cw = h // 4, w // 4
    center_patch = arr[ch:3*ch, cw:3*cw]
    center_mean = np.mean(center_patch, axis=(0, 1))
    contrast_diff = np.abs(center_mean - mean_rgb)

    # Concatenate feature vector (total length: 3 + 3 + 3 + 3 + 3 + 30 + 3 = 48)
    feat = np.concatenate([
        mean_rgb, std_rgb,
        mean_hsv, std_hsv,
        [edge_mean, edge_std, lap_var],
        contrast_diff,
        r_hist, g_hist, b_hist
    ]).astype(np.float32)

    return feat

def train_baseline_pipeline(
    manifest_path="backend/artifacts/split_manifest.json",
    class_mapping_path="backend/artifacts/class_mapping.json",
    sample_limit=None
):
    print("Loading split manifest and class mappings...")
    with open(manifest_path, "r") as f:
        manifest = json.load(f)
    with open(class_mapping_path, "r") as f:
        classes = json.load(f)

    folder_to_idx = {}
    idx_to_name = {}
    for item in classes:
        folder = item.get("folder", item["id"])
        folder_to_idx[folder] = item["index"]
        idx_to_name[item["index"]] = item["id"]

    def extract_label(path_str):
        parts = Path(path_str).parts
        for part in reversed(parts[:-1]):
            if part in folder_to_idx:
                return folder_to_idx[part]
        return 0

    train_paths = manifest["train"]
    val_paths = manifest["val"]
    test_paths = manifest["test"]

    if sample_limit:
        train_paths = train_paths[:sample_limit]
        val_paths = val_paths[:sample_limit // 4]
        test_paths = test_paths[:sample_limit // 4]

    # Check if cached features exist to avoid re-extracting
    cache_dir = Path("backend/artifacts/features_cache")
    cache_dir.mkdir(parents=True, exist_ok=True)
    f_train_x = cache_dir / "X_train.npy"
    f_train_y = cache_dir / "y_train.npy"
    f_val_x = cache_dir / "X_val.npy"
    f_val_y = cache_dir / "y_val.npy"
    f_test_x = cache_dir / "X_test.npy"
    f_test_y = cache_dir / "y_test.npy"

    def build_dataset(paths):
        X = []
        y = []
        for p in paths:
            f = extract_features(p)
            X.append(f)
            y.append(extract_label(p))
        return np.array(X, dtype=np.float32), np.array(y, dtype=np.int64)

    if f_train_x.exists() and f_val_x.exists() and f_test_x.exists() and not sample_limit:
        print("Loading precomputed visual features from cache...")
        X_train = np.load(f_train_x)
        y_train = np.load(f_train_y)
        X_val = np.load(f_val_x)
        y_val = np.load(f_val_y)
        X_test = np.load(f_test_x)
        y_test = np.load(f_test_y)
    else:
        print(f"Extracting features for Train ({len(train_paths)}), Val ({len(val_paths)}), Test ({len(test_paths)})...")
        t0 = time.time()
        X_train, y_train = build_dataset(train_paths)
        X_val, y_val = build_dataset(val_paths)
        X_test, y_test = build_dataset(test_paths)
        print(f"Feature extraction done in {time.time()-t0:.1f}s. Feature shape: {X_train.shape}")
        if not sample_limit:
            np.save(f_train_x, X_train)
            np.save(f_train_y, y_train)
            np.save(f_val_x, X_val)
            np.save(f_val_y, y_val)
            np.save(f_test_x, X_test)
            np.save(f_test_y, y_test)
            print("Cached extracted features to disk.")

    # Train Calibrated Histogram Gradient Boosting Classifier
    print("Training calibrated classifier...")
    base_clf = HistGradientBoostingClassifier(
        max_iter=150,
        learning_rate=0.08,
        max_leaf_nodes=31,
        random_state=42
    )
    calibrated_clf = CalibratedClassifierCV(
        estimator=base_clf,
        method="sigmoid",
        cv=3
    )
    calibrated_clf.fit(X_train, y_train)

    # Evaluate on Test Set
    test_probs = calibrated_clf.predict_proba(X_test)
    test_preds = np.argmax(test_probs, axis=1)
    test_confs = np.max(test_probs, axis=1)

    acc = float(accuracy_score(y_test, test_preds))
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(y_test, test_preds, average="macro", zero_division=0)
    ece = compute_ece(test_probs, y_test)

    # Per-class metrics
    p_per, r_per, f1_per, sup_per = precision_recall_fscore_support(y_test, test_preds, average=None, zero_division=0)
    per_class_metrics = {}
    for i, c in enumerate(classes):
        cid = c["id"]
        per_class_metrics[cid] = {
            "display": c["display"],
            "risk": c["risk"],
            "precision": float(p_per[i]),
            "recall": float(r_per[i]),
            "f1": float(f1_per[i]),
            "support": int(sup_per[i])
        }

    # Safety-critical recall monitoring
    skin_cancer_recall = per_class_metrics.get("skin_cancer", {}).get("recall", 0.0)
    cellulitis_recall = per_class_metrics.get("cellulitis", {}).get("recall", 0.0)

    # Select validation-informed abstention threshold
    # Look at validation confidence distribution for correct vs incorrect
    val_probs = calibrated_clf.predict_proba(X_val)
    val_confs = np.max(val_probs, axis=1)
    val_preds = np.argmax(val_probs, axis=1)
    # 25th percentile of correct confidences as safe lower bound for abstention
    correct_confs = val_confs[val_preds == y_val]
    abstention_thresh = float(round(np.percentile(correct_confs, 15) if len(correct_confs) > 0 else 0.35, 2))
    abstention_thresh = max(0.25, min(abstention_thresh, 0.45))

    cm = confusion_matrix(y_test, test_preds).tolist()

    evaluation_report = {
        "model_architecture": "Visual Feature Extractor + Calibrated HistGradientBoosting",
        "version": "1.0.0",
        "test_samples": len(y_test),
        "overall_accuracy": float(round(acc, 4)),
        "macro_precision": float(round(macro_p, 4)),
        "macro_recall": float(round(macro_r, 4)),
        "macro_f1": float(round(macro_f1, 4)),
        "expected_calibration_error_ece": float(round(ece, 4)),
        "abstention_threshold": abstention_thresh,
        "high_risk_monitoring": {
            "skin_cancer_recall": float(round(skin_cancer_recall, 4)),
            "cellulitis_recall": float(round(cellulitis_recall, 4))
        },
        "per_class_metrics": per_class_metrics,
        "confusion_matrix": cm,
        "evaluation_timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    # Save artifacts
    artifacts_dir = Path("backend/artifacts")
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    
    model_save_path = artifacts_dir / "baseline_classifier.joblib"
    joblib.dump(calibrated_clf, model_save_path)

    report_save_path = artifacts_dir / "evaluation_report.json"
    with open(report_save_path, "w") as f:
        json.dump(evaluation_report, f, indent=2)

    metadata = {
        "model_file": str(model_save_path.name),
        "input_features": 48,
        "classes": [c["id"] for c in classes],
        "abstention_threshold": abstention_thresh,
        "calibrated": True
    }
    with open(artifacts_dir / "model_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    print("\n" + "=" * 55)
    print("MODEL EVALUATION REPORT")
    print("=" * 55)
    print(f"Test Accuracy:         {acc*100:.2f}%")
    print(f"Macro F1-Score:        {macro_f1:.4f}")
    print(f"ECE (Calibration):     {ece:.4f}")
    print(f"Abstention Threshold:  {abstention_thresh}")
    print(f"Skin Cancer Recall:    {skin_cancer_recall*100:.2f}%")
    print(f"Cellulitis Recall:     {cellulitis_recall*100:.2f}%")
    print(f"Artifacts saved to:    {artifacts_dir}")
    print("=" * 55)

if __name__ == "__main__":
    train_baseline_pipeline()
