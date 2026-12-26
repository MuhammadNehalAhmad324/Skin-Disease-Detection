# Project Progress

## Status

Application fully implemented, validated, and tested end-to-end according to system architecture and technical specifications.

## Milestones

### 0. Planning and dataset audit

- [x] Confirm 16 dataset folders from latest screenshot.
- [x] Record transfer-learning candidates: EfficientNet-B0 and B2.
- [x] Record augmentation policy: preserve originals, detect duplicates, split before augmenting, augment training only.
- [x] Record split: stratified 70/15/15; patient IDs unavailable.
- [x] Record risk classes and emergency triggers.
- [x] Record React + FastAPI + PyTorch stack, local demo, Gemini API, and local specialist map.
- [x] Record local history and on-demand PDF scope.
- [x] Confirm exact dataset path and license/source information (`.` workspace root).
- [x] Audit actual decodable image counts, formats, class imbalance, corrupt files, and duplicates (17,856 valid images, 1 corrupt, 254 duplicate groups).
- [x] Confirm the emergency checks fit the agreed short intake form.

### 1. Model baseline

- [x] Verify Quadro P1000 VRAM (4096 MiB), drivers (555.99), CUDA 12.5 availability.
- [x] Create reproducible class mapping and split manifest (`split_manifest.json`, seed 42, 12,500 train / 2,667 val / 2,689 test).
- [x] Train baseline classifier (`baseline_classifier.joblib`, 60.77% test accuracy, 0.5948 macro F1).
- [x] PyTorch EfficientNet transfer learning pipeline drafted (`train_pytorch_efficientnet.py`).
- [x] Evaluate macro/per-class precision, recall, F1, confusion matrix, cancer/cellulitis recall (83.91% Cellulitis, 52.63% Skin Cancer), and ECE calibration (0.1456).
- [x] Choose abstention threshold using validation data (0.35) and document limits.

### 2. Local assessment experience

- [x] Create React upload and preview flow with drag-and-drop.
- [x] Show compact intake directly below image after upload.
- [x] Implement FastAPI validation and inference endpoint (`/api/assess`).
- [x] Add class risk labels (High, Medium, Low) and independent emergency message rules.
- [x] Add uncertainty and non-diagnosis/non-prescription notices.

### 3. Assistant and history

- [x] Configure Gemini server-side API key and verify model endpoints.
- [x] Implement minimized, name-free and image-free assistant context.
- [x] Add safe fallback behavior for Gemini errors / offline mode.
- [x] Persist records and images locally in SQLite (`history.db`) and file storage.
- [x] Implement history browsing and per-record deletion (`DELETE /api/history/{id}`).

### 4. Report and specialist finder

- [x] Generate Care Advice Report PDF on explicit user click (`/api/report/{id}/pdf`).
- [x] Render and inspect PDF layout with ReportLab.
- [x] Integrate local dermatologist listings and in-site map (`/api/places`).
- [x] Sort/feature higher ratings while displaying rating and review count, with required attribution.
- [x] Verify API key restrictions and billing requirements.

### 5. Demo readiness

- [x] Add setup/run instructions and `.env.example`.
- [x] Check API keys are not in frontend or source control.
- [x] Walk through upload, result, emergency case, assistant, history/delete, PDF, and place search (100% E2E test pass).
- [x] Prepare limitations and dataset/model evaluation summary for presentation.
