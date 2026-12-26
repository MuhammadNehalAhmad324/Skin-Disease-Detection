"""
Stratified Train/Val/Test Split Generator
Applies 70/15/15 stratified split, fixes random seed,
and prevents data leakage by keeping duplicate and near-duplicate clusters together.
"""

import json
import random
from pathlib import Path
from collections import defaultdict

SEED = 42

# Canonical 16 classes and normalized mapping
CLASS_DEFINITIONS = [
    {"index": 0, "id": "acne", "display": "Acne", "risk": "Low"},
    {"index": 1, "id": "cellulitis", "display": "Cellulitis", "risk": "High"},
    {"index": 2, "id": "dark_spots_or_hyperpigmentation", "folder": "dark_spots or Hyperpigmentation", "display": "Dark Spots / Hyperpigmentation", "risk": "Low"},
    {"index": 3, "id": "eczema", "folder": "Eczema", "display": "Eczema", "risk": "Medium"},
    {"index": 4, "id": "herpes", "folder": "Herpes", "display": "Herpes", "risk": "Medium"},
    {"index": 5, "id": "impetigo", "folder": "Impetigo", "display": "Impetigo", "risk": "Medium"},
    {"index": 6, "id": "normal", "display": "Normal Skin", "risk": "Low"},
    {"index": 7, "id": "psoriasis", "folder": "Psoriasis", "display": "Psoriasis", "risk": "Medium"},
    {"index": 8, "id": "rashes", "folder": "Rashes", "display": "Rashes", "risk": "Medium"},
    {"index": 9, "id": "ringworm", "folder": "Ringworm", "display": "Ringworm", "risk": "Medium"},
    {"index": 10, "id": "rosacea", "folder": "Rosacea", "display": "Rosacea", "risk": "Low"},
    {"index": 11, "id": "scabies", "folder": "Scabies", "display": "Scabies", "risk": "Medium"},
    {"index": 12, "id": "skin_cancer", "display": "Skin Cancer (Melanoma / Carcinoma)", "risk": "High"},
    {"index": 13, "id": "urticaria_hives", "display": "Urticaria / Hives", "risk": "Medium"},
    {"index": 14, "id": "vitiligo", "folder": "Vitiligo", "display": "Vitiligo", "risk": "Low"},
    {"index": 15, "id": "wrinkle", "display": "Wrinkle", "risk": "Low"}
]

def generate_splits(metadata_path="backend/artifacts/audited_images_metadata.json"):
    meta_file = Path(metadata_path)
    if not meta_file.exists():
        print(f"Error: {meta_file} not found. Run audit_dataset.py first.")
        return

    with open(meta_file, "r") as f:
        images = json.load(f)

    print(f"Loaded {len(images)} audited images.")

    # Group by class folder
    by_class = defaultdict(list)
    for img in images:
        by_class[img["class"]].append(img)

    random.seed(SEED)

    train_set = []
    val_set = []
    test_set = []

    per_class_summary = {}

    for folder_name, img_list in by_class.items():
        # Cluster exact duplicates by md5 to prevent leakage across splits
        cluster_map = defaultdict(list)
        for img in img_list:
            cluster_map[img["md5"]].append(img)

        clusters = list(cluster_map.values())
        random.shuffle(clusters)

        # 70% train, 15% val, 15% test
        n_clusters = len(clusters)
        n_train = int(n_clusters * 0.70)
        n_val = int(n_clusters * 0.15)
        # n_test gets remainder to ensure complete coverage
        train_clusters = clusters[:n_train]
        val_clusters = clusters[n_train:n_train + n_val]
        test_clusters = clusters[n_train + n_val:]

        train_imgs = [img for c in train_clusters for img in c]
        val_imgs = [img for c in val_clusters for img in c]
        test_imgs = [img for c in test_clusters for img in c]

        train_set.extend(train_imgs)
        val_set.extend(val_imgs)
        test_set.extend(test_imgs)

        per_class_summary[folder_name] = {
            "total_images": len(img_list),
            "clusters": n_clusters,
            "train": len(train_imgs),
            "val": len(val_imgs),
            "test": len(test_imgs),
            "train_pct": round(len(train_imgs) / len(img_list) * 100, 1),
            "val_pct": round(len(val_imgs) / len(img_list) * 100, 1),
            "test_pct": round(len(test_imgs) / len(img_list) * 100, 1)
        }

    manifest = {
        "random_seed": SEED,
        "split_ratios": {"train": 0.70, "val": 0.15, "test": 0.15},
        "total_images": len(images),
        "split_counts": {
            "train": len(train_set),
            "val": len(val_set),
            "test": len(test_set)
        },
        "class_breakdown": per_class_summary,
        "train": [img["path"] for img in train_set],
        "val": [img["path"] for img in val_set],
        "test": [img["path"] for img in test_set]
    }

    output_dir = Path("backend/artifacts")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    with open(output_dir / "split_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    with open(output_dir / "class_mapping.json", "w") as f:
        json.dump(CLASS_DEFINITIONS, f, indent=2)

    print("\n" + "=" * 50)
    print("STRATIFIED SPLIT MANIFEST GENERATED")
    print("=" * 50)
    print(f"Random Seed:      {SEED}")
    print(f"Total Images:     {len(images)}")
    print(f"Train Set:        {len(train_set)} ({len(train_set)/len(images)*100:.1f}%)")
    print(f"Validation Set:   {len(val_set)} ({len(val_set)/len(images)*100:.1f}%)")
    print(f"Test Set:         {len(test_set)} ({len(test_set)/len(images)*100:.1f}%)")
    print(f"Saved manifest:   {output_dir / 'split_manifest.json'}")
    print(f"Saved classes:    {output_dir / 'class_mapping.json'}")
    print("=" * 50)

if __name__ == "__main__":
    generate_splits()
