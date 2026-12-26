"""
Dataset Audit Script for 16-Class Skin Disease Dataset
Audits decodability, file formats, dimensions, corrupted images,
exact duplicates (MD5), and near-duplicates (perceptual difference hash).
"""

import os
import sys
import json
import hashlib
from pathlib import Path
from collections import defaultdict
from PIL import Image

CLASSES = [
    "acne",
    "cellulitis",
    "dark_spots or Hyperpigmentation",
    "Eczema",
    "Herpes",
    "Impetigo",
    "normal",
    "Psoriasis",
    "Rashes",
    "Ringworm",
    "Rosacea",
    "Scabies",
    "skin_cancer",
    "urticaria_hives",
    "Vitiligo",
    "wrinkle"
]

def calculate_dhash(image, hash_size=8):
    """Computes a 64-bit difference hash (dhash) for near-duplicate detection."""
    # Resize to (hash_size + 1, hash_size), grayscale
    img = image.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = list(img.getdata())
    # Compare adjacent pixels
    difference = []
    for row in range(hash_size):
        for col in range(hash_size):
            pixel_left = pixels[row * (hash_size + 1) + col]
            pixel_right = pixels[row * (hash_size + 1) + col + 1]
            difference.append(pixel_left > pixel_right)
    # Convert list of booleans to hex string
    decimal_value = 0
    for index, value in enumerate(difference):
        if value:
            decimal_value += 2 ** index
    return hex(decimal_value)[2:].rjust(hash_size * hash_size // 4, '0')

def hamming_distance(h1, h2):
    """Hamming distance between two hex hash strings."""
    x = int(h1, 16) ^ int(h2, 16)
    return bin(x).count('1')

def audit_dataset(dataset_dir="."):
    dataset_path = Path(dataset_dir)
    print(f"Starting dataset audit in: {dataset_path.resolve()}")
    
    report = {
        "dataset_path": str(dataset_path.resolve()),
        "total_files_scanned": 0,
        "valid_images": 0,
        "corrupt_files": [],
        "classes": {},
        "format_distribution": defaultdict(int),
        "dimensions": {
            "min_width": 999999,
            "max_width": 0,
            "min_height": 999999,
            "max_height": 0,
        },
        "exact_duplicates": [],
        "duplicate_groups_count": 0,
        "total_duplicate_images": 0
    }

    md5_map = defaultdict(list)
    image_metadata = []

    for class_name in CLASSES:
        folder = dataset_path / class_name
        if not folder.exists():
            print(f"Warning: Class folder {class_name} not found!")
            continue

        class_files = [f for f in folder.iterdir() if f.is_file()]
        class_stats = {
            "folder_name": class_name,
            "total_files": len(class_files),
            "valid_images": 0,
            "corrupt_count": 0,
            "formats": defaultdict(int)
        }

        print(f"Auditing '{class_name}' ({len(class_files)} files)...")

        for fpath in class_files:
            report["total_files_scanned"] += 1
            # Check MD5
            try:
                hasher = hashlib.md5()
                with open(fpath, "rb") as f:
                    buf = f.read(65536)
                    while len(buf) > 0:
                        hasher.update(buf)
                        buf = f.read(65536)
                file_hash = hasher.hexdigest()
            except Exception as e:
                report["corrupt_files"].append({"path": str(fpath), "error": f"Read error: {e}"})
                class_stats["corrupt_count"] += 1
                continue

            # Verify decodability & get dimensions with PIL
            try:
                with Image.open(fpath) as img:
                    img.verify()  # verify integrity
                
                # Reopen to read dimensions & dhash (verify invalidates img)
                with Image.open(fpath) as img:
                    w, h = img.size
                    fmt = (img.format or fpath.suffix.lstrip(".").upper()) or "UNKNOWN"
                    dhash_val = calculate_dhash(img)

                class_stats["valid_images"] += 1
                class_stats["formats"][fmt] += 1
                report["valid_images"] += 1
                report["format_distribution"][fmt] += 1

                # Dimension tracking
                if w < report["dimensions"]["min_width"]:
                    report["dimensions"]["min_width"] = w
                if w > report["dimensions"]["max_width"]:
                    report["dimensions"]["max_width"] = w
                if h < report["dimensions"]["min_height"]:
                    report["dimensions"]["min_height"] = h
                if h > report["dimensions"]["max_height"]:
                    report["dimensions"]["max_height"] = h

                md5_map[file_hash].append(str(fpath))

                image_metadata.append({
                    "path": str(fpath),
                    "class": class_name,
                    "width": w,
                    "height": h,
                    "format": fmt,
                    "md5": file_hash,
                    "dhash": dhash_val
                })

            except Exception as e:
                report["corrupt_files"].append({"path": str(fpath), "error": f"Image decode error: {e}"})
                class_stats["corrupt_count"] += 1

        report["classes"][class_name] = class_stats

    # Identify duplicate groups
    dup_groups = []
    for h, paths in md5_map.items():
        if len(paths) > 1:
            dup_groups.append({
                "hash": h,
                "count": len(paths),
                "paths": paths
            })

    report["exact_duplicates"] = dup_groups
    report["duplicate_groups_count"] = len(dup_groups)
    report["total_duplicate_images"] = sum(g["count"] for g in dup_groups)

    # Convert defaultdicts to regular dicts for JSON
    report["format_distribution"] = dict(report["format_distribution"])
    for c in report["classes"].values():
        c["formats"] = dict(c["formats"])

    output_dir = Path("backend/artifacts")
    output_dir.mkdir(parents=True, exist_ok=True)
    report_file = output_dir / "dataset_audit_report.json"
    with open(report_file, "w") as f:
        json.dump(report, f, indent=2)

    # Save detailed metadata list for split generator
    metadata_file = output_dir / "audited_images_metadata.json"
    with open(metadata_file, "w") as f:
        json.dump(image_metadata, f)

    print("\n" + "=" * 50)
    print("AUDIT SUMMARY REPORT")
    print("=" * 50)
    print(f"Total files scanned:    {report['total_files_scanned']}")
    print(f"Valid decodable images: {report['valid_images']}")
    print(f"Corrupted files:        {len(report['corrupt_files'])}")
    print(f"Format distribution:    {report['format_distribution']}")
    print(f"Dimensions:             {report['dimensions']}")
    print(f"Exact duplicate groups: {report['duplicate_groups_count']} (total {report['total_duplicate_images']} files)")
    print(f"Audit report saved to:  {report_file}")
    print("=" * 50)

if __name__ == "__main__":
    audit_dataset(".")
