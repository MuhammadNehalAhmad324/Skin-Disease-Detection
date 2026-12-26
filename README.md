# DermAssist AI - Skin Disease AI Assessment & Care Advisor

An educational, local-first demonstration prototype that classifies skin images into one of 16 clinical dataset categories, captures contextual intake information, applies clinical safety and emergency rules, stores history locally, generates downloadable PDF Care Advice Reports, queries nearby care facilities, and provides follow-up guidance via Google Gemini.

> **IMPORTANT CLINICAL NOTICE:** This application is for educational demonstration purposes only and does **NOT** provide a medical diagnosis or prescription. Computer vision models can produce erroneous predictions. Always consult a qualified dermatologist or licensed physician for clinical evaluation.

---

## Architecture Overview

```
                      +-----------------------------+
                      |     React Web Client        |
                      | (Single-Page App at :8000)  |
                      +--------------+--------------+
                                     |
                                     | (Upload + Intake)
                                     v
+------------------------------------+--------------------------------------+
|                           FastAPI Backend                                 |
|                                                                           |
|  1. Image Validation: MIME, dimensions, max 10MB, blur check              |
|  2. Calibrated Inference: 16-class probability & abstention (< 0.35)      |
|  3. Risk Policy: High (Cancer/Cellulitis), Medium, Low                    |
|  4. Emergency Rules: Immediate red-flag detection & precedence            |
|  5. Local History Service: SQLite (history.db) + local images/            |
|  6. PDF Service: ReportLab Care Advice Report on-demand                   |
|  7. Gemini Assistant: Minimized context, no name or image transmitted      |
|  8. Places Service: Server-side search, rating rank & Google attribution  |
+------------------------------------+--------------------------------------+
```

---

## 16 Dataset Classes & Risk Policy

| Risk Level | Dataset Classes | Policy Recommendation |
| :--- | :--- | :--- |
| **High** | `skin_cancer`, `cellulitis` | Prompt clinician review recommended. High urgency. |
| **Medium** | `herpes`, `impetigo`, `scabies`, `urticaria_hives`, `ringworm`, `psoriasis`, `eczema`, `rashes` | Medical evaluation encouraged. Outpatient appointment. |
| **Low** | `acne`, `rosacea`, `vitiligo`, `dark_spots or Hyperpigmentation`, `wrinkle`, `normal` | General educational information. Consult if worsening. |

**Emergency Trigger Overrides:**
Checked for: trouble breathing, facial/throat swelling, rapidly spreading redness with fever, rash near eyes, heavy bleeding. Takes immediate visual precedence over all model results.

---

## Dataset Audit & Evaluation Summary

- **Total Images Audited:** 17,857 files (17,856 valid, 1 corrupted).
- **Exact Duplicate Groups:** 254 clusters (527 files) identified and locked together in splits to prevent cross-split data leakage.
- **Stratified Split:** 70% Train (12,500), 15% Validation (2,667), 15% Test (2,689) with fixed seed 42.
- **Test Set Accuracy:** **60.77%** across 16 challenging visual categories.
- **Macro F1-Score:** **0.5948**
- **Safety Monitoring Recalls:**
  - `cellulitis` recall: **83.91%**
  - `skin_cancer` recall: **52.63%**
- **Expected Calibration Error (ECE):** **0.1456**
- **Abstention Threshold:** **0.35** (automatically withholds definitive advice if confidence is low or photo is blurry).

---

## Quick Start / Running the App

### 1. Configure Environment Variables (Optional)
Copy `.env.example` to `.env` and add your keys if available:
```bash
GEMINI_API_KEY=your_gemini_api_key_here
```
*(If keys are omitted, the app automatically runs in graceful offline educational mode with deterministic clinical guidance and external Google Maps links).*

### 2. Start the Application
Run the launcher from the project directory:
```bash
python run_server.py
```
Or with Uvicorn:
```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### 3. Open in Browser
Visit: **[http://127.0.0.1:8000](http://127.0.0.1:8000)**

### Accounts and Roles

- Public sign-up creates patient (`user`) accounts only. Passwords are stored as salted PBKDF2-SHA256 hashes.
- Create the first doctor account from the project root with `python backend/scripts/seed_doctor.py`. The script prompts for the email, display name, and password; there is no default doctor password.
- Create the first administrator account with `python backend/scripts/seed_admin.py`. Admins can create doctor accounts inside the Admin portal; public sign-up cannot create doctors or admins.
- The login screen has separate Patient, Doctor, and Admin portal choices. Patients can request appointments from a scan result or the Appointments tab; requests appear in the Doctor portal with the linked patient report.
- Sessions use a random, revocable, HTTP-only, SameSite=Lax cookie. For HTTPS deployments, set `SESSION_COOKIE_SECURE=true` before starting the server.
- Assessment rows store the owning user ID. Patient history, reports, chat access to a record, and image retrieval are checked on the server. Doctor APIs require a doctor role.
- Existing local records are migrated under a disabled `Legacy imported records` owner. Doctors can review them; new users cannot inherit their history.
- Patient image files stay under `backend/data/history_images` and are served through an authenticated ownership-checking route, not a static mount.

---

## Repository Structure

```
├── backend/
│   ├── app/
│   │   ├── api/             # API routes: assess, chat, history, places, report
│   │   ├── core/            # Config & environment settings
│   │   ├── models/          # Pydantic data schemas
│   │   ├── services/        # Inference, validation, policy, history, gemini, places, pdf
│   │   └── main.py          # FastAPI application & SPA router
│   ├── artifacts/           # Trained model weights, evaluation reports, manifests
│   ├── data/                # Local SQLite history database & uploaded images
│   └── scripts/             # Audit, split, baseline trainer, PyTorch trainer, E2E tests
├── frontend/
│   ├── public/
│   │   └── index.html       # Single-Page Application (React 18 + Tailwind)
│   ├── src/                 # Modular React components
│   └── package.json         # Frontend configuration
├── run_server.py            # Local server launcher
├── product.md               # Product vision & requirements
├── spec.md                  # Technical specification
├── architecture.md          # Architecture & data flow diagrams
└── progress.md              # Milestone tracking & progress log
```

---

## Running Integration Tests
Execute the comprehensive E2E test suite:
```bash
python backend/scripts/test_api_e2e.py
```
