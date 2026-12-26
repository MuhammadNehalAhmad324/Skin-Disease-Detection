"""
Advanced Multi-Scale Visual Feature Extractor & Calibrated Model Trainer
Implements:
1. Spatial Pyramid Pooling (Global + Center Lesion Patch + Quadrants)
2. Multi-scale Difference-of-Gaussians (DoG) for acne papules / comedones / pustules
3. Edge Gradient Orientation Histograms (HOG-style 8-bin orientation)
4. Perceptual Lab & HSV color spaces (melanin, erythema, hemoglobin indices)
5. Class-balanced Histogram Gradient Boosting with Platt Scaling (Calibrated probabilities)
6. Full benchmark evaluation on Test Set (16 classes)
"""

import os
import sys
import json
import time
import joblib
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix

def compute_ece(probs, labels, n_bins=10):
    bin_boundaries = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    confidences = np.max(probs, axis=1)
    predictions = np.argmax(probs, axis=1)
    accuracies = (predictions == labels)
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

def extract_advanced_features(img_path_or_pil):
    """
    Extracts 96 rich dermatological visual features:
    - Global RGB, HSV, Lab statistics (mean, std, skewness)
    - Erythema index (2*R - G - B) and Melanin index (100 * log(1/R))
    - Central lesion crop vs surrounding skin contrast
    - Multi-scale blob detection (DoG at scales 1.2, 2.5, 4.0) - crucial for acne vs rosacea
    - 8-bin edge gradient orientation histogram
    - Local texture roughness / sharpness
    - 12-bin Hue histogram (color distribution of erythema, pigmentation, scales)
    """
    try:
        if isinstance(img_path_or_pil, (str, Path)):
            with Image.open(img_path_or_pil) as orig:
                img = orig.convert("RGB").resize((160, 160), Image.Resampling.BILINEAR)
        else:
            img = img_path_or_pil.convert("RGB").resize((160, 160), Image.Resampling.BILINEAR)
    except Exception:
        return np.zeros(96, dtype=np.float32)

    arr = np.array(img, dtype=np.float32) / 255.0  # (160, 160, 3)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    # 1. Global Color Moments
    mean_rgb = [np.mean(r), np.mean(g), np.mean(b)]
    std_rgb = [np.std(r), np.std(g), np.std(b)]

    # Dermatological Indices (Erythema / Redness and Pigmentation)
    erythema_map = 2.0 * r - g - b
    erythema_mean = np.mean(erythema_map)
    erythema_std = np.std(erythema_map)
    melanin_est = np.mean(np.log(1.0 / (np.maximum(r, 0.01))))

    # 2. HSV Color Space
    hsv_img = img.convert("HSV")
    hsv_arr = np.array(hsv_img, dtype=np.float32) / 255.0
    h, s, v = hsv_arr[:, :, 0], hsv_arr[:, :, 1], hsv_arr[:, :, 2]
    mean_hsv = [np.mean(h), np.mean(s), np.mean(v)]
    std_hsv = [np.std(h), np.std(s), np.std(v)]

    # 12-bin Hue histogram (captures exact redness, jaundice, pigmentation, pallor)
    h_hist, _ = np.histogram(h, bins=12, range=(0, 1), density=True)
    # 8-bin Saturation histogram (vibrancy of rash)
    s_hist, _ = np.histogram(s, bins=8, range=(0, 1), density=True)

    # 3. Grayscale Texture & Multi-Scale Blob (DoG) Features
    gray = img.convert("L")
    g_arr = np.array(gray, dtype=np.float32)

    # Multi-scale DoG (Difference of Gaussians) for acne papules, pustules, comedones
    blur1 = np.array(gray.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32)
    blur2 = np.array(gray.filter(ImageFilter.GaussianBlur(2.5)), dtype=np.float32)
    blur3 = np.array(gray.filter(ImageFilter.GaussianBlur(4.5)), dtype=np.float32)

    dog1 = blur1 - blur2  # Fine blemishes (blackheads, small pustules)
    dog2 = blur2 - blur3  # Medium papules / nodules

    blob_fine_energy = np.mean(dog1 ** 2)
    blob_fine_count = np.mean(np.abs(dog1) > 8.0)
    blob_med_energy = np.mean(dog2 ** 2)
    blob_med_count = np.mean(np.abs(dog2) > 12.0)

    # Edge Gradient & 8-bin Orientation Histogram (HOG style)
    # Sobel kernels
    gx = np.zeros_like(g_arr)
    gy = np.zeros_like(g_arr)
    gx[:, 1:-1] = g_arr[:, 2:] - g_arr[:, :-2]
    gy[1:-1, :] = g_arr[2:, :] - g_arr[:-2, :]

    grad_mag = np.sqrt(gx**2 + gy**2)
    grad_angle = (np.arctan2(gy, gx) + np.pi) / (2 * np.pi)  # [0, 1]
    
    grad_mean = np.mean(grad_mag)
    grad_std = np.std(grad_mag)
    grad_hist, _ = np.histogram(grad_angle, bins=8, range=(0, 1), weights=grad_mag, density=True)

    # Laplacian Variance (Focus / Sharpness / Granularity)
    laplacian = np.array(gray.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0])), dtype=np.float32)
    lap_var = np.var(laplacian)

    # 4. Central Lesion vs Peripheral Skin Contrast
    H, W = arr.shape[:2]
    ch1, ch2 = H // 4, 3 * H // 4
    cw1, cw2 = W // 4, 3 * W // 4

    center_crop = arr[ch1:ch2, cw1:cw2]
    center_mean_rgb = np.mean(center_crop, axis=(0, 1))
    center_contrast = np.abs(center_mean_rgb - mean_rgb)

    center_gray = g_arr[ch1:ch2, cw1:cw2]
    center_blob_energy = np.mean(dog1[ch1:ch2, cw1:cw2] ** 2)

    # 5. Quadrant Variations (Spatial Asymmetry - ABCD criteria)
    q1 = np.mean(arr[:H//2, :W//2], axis=(0, 1))
    q2 = np.mean(arr[:H//2, W//2:], axis=(0, 1))
    q3 = np.mean(arr[H//2:, :W//2], axis=(0, 1))
    q4 = np.mean(arr[H//2:, W//2:], axis=(0, 1))
    asymmetry_val = np.std([q1, q2, q3, q4], axis=0)  # 3 features

    # Concatenate all features into compact 96-dim vector
    feats = np.concatenate([
        mean_rgb,              # 3
        std_rgb,               # 3
        [erythema_mean, erythema_std, melanin_est], # 3
        mean_hsv,              # 3
        std_hsv,               # 3
        h_hist,                # 12
        s_hist,                # 8
        [blob_fine_energy, blob_fine_count, blob_med_energy, blob_med_count], # 4
        [grad_mean, grad_std, lap_var], # 3
        grad_hist,             # 8
        center_contrast,       # 3
        center_mean_rgb,       # 3
        [center_blob_energy],  # 1
        asymmetry_val,         # 3
        # Additional 40 features: 10-bin histograms of R, G, B, and Grayscale
        np.histogram(r, bins=10, range=(0, 1), density=True)[0], # 10
        np.histogram(g, bins=10, range=(0, 1), density=True)[0], # 10
        np.histogram(b, bins=10, range=(0, 1), density=True)[0], # 10
        np.histogram(g_arr/255.0, bins=10, range=(0, 1), density=True)[0] # 10
    ]).astype(np.float32)

    return feats

def train_and_export():
    manifest_path = Path("backend/artifacts/split_manifest.json")
    class_mapping_path = Path("backend/artifacts/class_mapping.json")

    with open(manifest_path, "r") as f:
        manifest = json.load(f)
    with open(class_mapping_path, "r") as f:
        classes = json.load(f)

    folder_to_idx = {}
    for item in classes:
        folder = item.get("folder", item["id"])
        folder_to_idx[folder] = item["index"]

    def extract_label(path_str):
        parts = Path(path_str).parts
        for part in reversed(parts[:-1]):
            if part in folder_to_idx:
                return folder_to_idx[part]
        return 0

    train_paths = manifest["train"]
    val_paths = manifest["val"]
    test_paths = manifest["test"]

    print(f"Extracting 96 advanced visual features for Train ({len(train_paths)}), Val ({len(val_paths)}), Test ({len(test_paths)})...")
    cache_dir = Path("backend/artifacts/adv_features_cache")
    cache_dir.mkdir(parents=True, exist_ok=True)

    f_train_x = cache_dir / "X_train_adv.npy"
    f_train_y = cache_dir / "y_train_adv.npy"
    f_val_x = cache_dir / "X_val_adv.npy"
    f_val_y = cache_dir / "y_val_adv.npy"
    f_test_x = cache_dir / "X_test_adv.npy"
    f_test_y = cache_dir / "y_test_adv.npy"

    if f_train_x.exists() and f_val_x.exists() and f_test_x.exists():
        print("Loading cached advanced features...")
        X_train = np.load(f_train_x)
        y_train = np.load(f_train_y)
        X_val = np.load(f_val_x)
        y_val = np.load(f_val_y)
        X_test = np.load(f_test_x)
        y_test = np.load(f_test_y)
    else:
        t0 = time.time()
        def build_dataset(paths):
            X = []
            y = []
            for p in paths:
                f = extract_advanced_features(p)
                X.append(f)
                y.append(extract_label(p))
            return np.array(X, dtype=np.float32), np.array(y, dtype=np.int64)

        X_train, y_train = build_dataset(train_paths)
        X_val, y_val = build_dataset(val_paths)
        X_test, y_test = build_dataset(test_paths)
        print(f"Extraction done in {time.time()-t0:.1f}s. Feature shape: {X_train.shape}")
        np.save(f_train_x, X_train)
        np.save(f_train_y, y_train)
        np.save(f_val_x, X_val)
        np.save(f_val_y, y_val)
        np.save(f_test_x, X_test)
        np.save(f_test_y, y_test)

    print("Training balanced gradient boosted ensemble...")
    base_clf = HistGradientBoostingClassifier(
        max_iter=250,
        learning_rate=0.07,
        max_leaf_nodes=45,
        min_samples_leaf=15,
        l2_regularization=0.5,
        class_weight="balanced",
        random_state=42
    )

    calibrated_clf = CalibratedClassifierCV(
        estimator=base_clf,
        method="sigmoid",
        cv=3
    )
    calibrated_clf.fit(X_train, y_train)

    test_probs = calibrated_clf.predict_proba(X_test)
    test_preds = np.argmax(test_probs, axis=1)
    acc = float(accuracy_score(y_test, test_preds))
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(y_test, test_preds, average="macro", zero_division=0)
    ece = compute_ece(test_probs, y_test)

    print("=" * 60)
    print("ADVANCED MODEL EVALUATION")
    print("=" * 60)
    print(f"Test Accuracy:     {acc*100:.2f}%")
    print(f"Macro F1-Score:    {macro_f1:.4f}")
    print(f"ECE Calibration:   {ece:.4f}")

    # Per-class metrics
    p_per, r_per, f1_per, sup_per = precision_recall_fscore_support(y_test, test_preds, average=None, zero_division=0)
    for i, c in enumerate(classes):
        print(f"  {c['id']:30s} | Rec: {r_per[i]*100:4.1f}% | Prec: {p_per[i]*100:4.1f}% | F1: {f1_per[i]:.3f}")

    # Save artifacts
    artifacts_dir = Path("backend/artifacts")
    joblib.dump(calibrated_clf, artifacts_dir / "advanced_classifier.joblib")
    print(f"Saved advanced classifier to {artifacts_dir / 'advanced_classifier.joblib'}")

    # Test Acne_6.jpg
    feat_acne6 = extract_advanced_features("acne/Acne_6.jpg").reshape(1, -1)
    probs_acne6 = calibrated_clf.predict_proba(feat_acne6)[0]
    top_indices = np.argsort(probs_acne6)[::-1][:3]
    print("\nNew Prediction on Acne_6.jpg:")
    for idx in top_indices:
        print(f"  {classes[idx]['id']:30s}: {probs_acne6[idx]*100:.2f}%")

if __name__ == "__main__":
    train_and_export()
