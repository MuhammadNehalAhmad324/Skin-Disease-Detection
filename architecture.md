# System Architecture

## Overview

Local React client communicates with a FastAPI service on the same computer. FastAPI validates uploads, runs a PyTorch classifier, applies explicit risk/safety rules, stores assessment history locally, creates PDF reports, and proxies approved text-only context to Gemini. Nearby specialists use local sample data and an in-site OpenStreetMap/CARTO map. No cloud app deployment is planned for the MVP.

```mermaid
flowchart LR
  U[User] --> R[React local web app]
  R -->|image and intake| F[FastAPI]
  F --> V[Image validation and quality checks]
  V --> M[PyTorch classifier]
  M --> S[Risk and emergency rules]
  S --> D[(Local history store and image files)]
  S --> R
  R -->|chat question| F
  F -->|prediction and minimized answers; no name or image| G[Gemini API]
  G --> F --> R
  R -->|area search| F
  F --> P[Local specialist listings]
  P --> F --> R
  R -->|download request| F
  F --> PDF[Care Advice PDF]
```

## Components

### React Frontend

- Single assessment page: upload preview, then compact intake form directly beneath the image.
- Results state: predicted class, confidence wording, risk label, safety/emergency banners, advice, follow-up chat.
- History page/panel: locally saved assessments, detail view, delete action.
- Specialist results and PDF download action.
- No secrets or provider API keys in client bundle.

### FastAPI Backend

- Upload endpoint validates content, size, dimensions, and decoding.
- Inference service loads a versioned PyTorch model and preprocessing configuration once at startup.
- Policy service maps class to risk and evaluates urgent symptoms independently.
- History service persists assessment metadata and image locally.
- Gemini service sends minimized text context and applies response validation/fallback.
- Places service performs server-side search and returns required attribution fields.
- PDF service renders report from the saved record and supplied image on download request.

### Model Training and Artifact

- Offline training scripts/notebooks audit data, detect duplicates, create a fixed stratified 70/15/15 manifest, augment training only, train B0 and B2, evaluate, and save artifacts.
- Candidate selection based on held-out metrics and safety-focused class recall/calibration, not model size or raw accuracy alone.
- Runtime artifact includes weights, exact class order, transforms, version, and validation-selected abstention threshold.
- Quadro P1000 capability is verified before selecting image size/batch size; use B0 first for the short demo timeline and benchmark B2 as compute permits.

## Data Flow and Trust Boundaries

1. Browser uploads image and form data to localhost backend.
2. Backend validates image, stores local copy and record, then runs CNN on image only.
3. Backend applies risk mapping and emergency flags based on intake answers.
4. Result returned to browser; image and answers remain in local history.
5. For assistant requests, backend sends only class, confidence caveat, risk, relevant answers, and necessary chat context to Gemini. Name and image are excluded.
6. Specialist query uses user-entered location and local specialist listings.
7. PDF is generated locally from selected saved record after user click.

## Suggested Repository Layout

```text
backend/
  app/main.py
  app/api/
  app/services/
  app/models/
  data/                 # ignored; user dataset not committed
  artifacts/            # ignored or separately managed model weights
  scripts/              # audit, split, train, evaluate
frontend/
  src/
  public/
product.md
spec.md
architecture.md
progress.md
.env.example
```

## Local Configuration

- Backend environment variables for Gemini key, Places key, local data directory, model artifact path, and allowed local frontend origin.
- `.env` and data/artifact folders excluded from version control; `.env.example` contains names only.
- Bind services to localhost for demo. Avoid exposing development server to the network.
- Restrict API keys at provider console where available; check current billing and API terms.

## Failure Handling

- Invalid/unreadable image: explain and ask for a supported clearer file; do not run inference.
- Poor quality or uncertain prediction: abstain and direct toward clinician review.
- Gemini outage/quota: show fixed, safe class education/referral text without blocking results.
- Places outage/no results: explain and allow user to search externally; do not fabricate providers.
- Local storage error: do not claim history/report saved; show actionable error.

## Security and Privacy Notes

- Local storage is accessible to users of the computer; disclose this and support record deletion.
- Never send name or photo to Gemini. Minimize health answers sent to the API.
- Do not store secrets in frontend or logs.
- Escape/sanitize text rendered from user answers and external Places fields.
- No deployment/public access in MVP.
