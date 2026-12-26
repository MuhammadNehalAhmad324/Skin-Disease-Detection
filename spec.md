# Functional and Technical Specification

## Product Constraints

- Local demo, single-machine deployment.
- Frontend: React. Backend: FastAPI. Model/training: PyTorch.
- Hardware available: NVIDIA Quadro P1000. Actual VRAM, CUDA compatibility, and feasible batch size must be checked at setup.
- Online assistant provider: Gemini API. Keep the API key on the backend in an environment variable.
- Target demo date: three days from planning. Prefer a runnable baseline and clear limitations over unvalidated claims.
- Use all 16 confirmed folder classes listed in `product.md`.

## Data and Model Requirements

1. Audit dataset path, file extensions, decodability, dimensions, class counts, duplicate/near-duplicate images, and label spelling.
2. Preserve originals. Do not create augmented files as extra independent samples.
3. Detect exact and visually similar duplicates before splitting. Keep identifiable related images together where feasible. Patient IDs are unavailable; residual leakage risk must be documented.
4. Split originals stratified by class into 70% train, 15% validation, 15% test. Fix and record random seed and split manifest. No test-set tuning.
5. Apply augmentation on the fly to training only. Use medically conservative transformations: modest rotation/translation/crop and brightness/contrast changes; horizontal flip only if acceptable for the dataset. Avoid transformations that alter lesion morphology or diagnostic color cues. Validation/test remain unchanged.
6. Train transfer-learning candidates EfficientNet-B0 and EfficientNet-B2 on identical splits and preprocessing. Start with frozen backbone and new 16-class head; fine-tune selected upper layers if compute/time allows. The P1000 may constrain B2; record memory and runtime and use smaller batch size/mixed precision only if supported and stable.
7. Report accuracy plus macro and per-class precision, recall, F1, confusion matrix, and class support. Emphasize `skin_cancer` and `cellulitis` recall. Assess calibration (e.g. reliability plot/ECE) before calling scores probabilities; until calibrated, label outputs as model confidence, not probability of disease.
8. Define a low-confidence/poor-image abstention path after validation rather than forcing a class. Threshold is a validation decision, not an arbitrary medical threshold.
9. Save model weights, class-index mapping, preprocessing configuration, split manifest, and evaluation report with version information.

## Image Upload and Intake

- Upload image and show preview; then reveal the intake form directly below it on the same page.
- Accept common raster formats (JPEG/PNG/WebP); enforce configurable file-size and decoded-dimension limits, validate MIME/content, reject malformed files, and avoid trusting client filenames.
- Intake fields:
  1. Required patient name (stored locally; never sent to Gemini).
  2. Duration: days / weeks / months / years / not sure (optional).
  3. Recent change or spread: yes / no / not sure (optional).
  4. Symptoms multi-select: itching / pain / burning / bleeding / none / other (optional).
  5. Body area: predefined broad body-area list / not sure (optional).
  6. Age group: under 18 / 18–29 / 30–44 / 45–59 / 60+ / prefer not to say (optional); gender optional with prefer-not-to-say, shown as patient detail and not needed for model.
  7. Emergency warning checks can be collected as part of the symptom question or a concise additional checkbox group: trouble breathing, face/lip swelling, rapidly spreading redness with fever, rash near eyes, heavy bleeding. This expands beyond the original six questions but is required for the agreed emergency handling; keep the visible form compact and clarify if answers overlap.
- Answers never enter CNN input. They may contextualize advice and trigger safety messages only.
- Do not infer a disease from symptoms.

## Result, Risk, and Safety

- Display predicted class, model confidence, class-based risk label, and a reminder that image predictions may be wrong.
- Risk mapping (product policy supplied by user; not clinically validated):
  - High: `skin_cancer`, `cellulitis`.
  - Medium: `herpes`, `impetigo`, `scabies`, `urticaria_hives`, `ringworm`, `psoriasis`, `eczema`, `rashes`.
  - Low: `acne`, `rosacea`, `vitiligo`, `dark_spots or Hyperpigmentation`, `wrinkle`, `normal`.
- Emergency symptom overlay for trouble breathing, facial/lip swelling, rapidly spreading redness with fever, rash near eyes, or heavy bleeding, independent of model result and class risk. Phrase as seek emergency care now; do not diagnose.
- High risk: clearly advise prompt clinician review. Medium: encourage appropriate medical review/treatment, especially if worsening/persistent. Low: general education only; say low-risk class label does not rule out a serious condition.
- Poor image/low confidence: abstain from definitive class advice, ask for a clearer image or clinician review.
- Results page and PDF must both show: “This is not a diagnosis or prescription. The model can be wrong. Seek a qualified healthcare professional for medical concerns.” Emergency message takes precedence visually.

## Gemini Assistant

- Use Gemini API from FastAPI only; key in environment variable, excluded from source control and frontend bundle.
- Send only the predicted class, model confidence (with uncertainty caveat), risk label, relevant non-identifying intake answers, and the conversation context needed for follow-up. Never send patient name or uploaded image.
- System instructions prohibit diagnosis, prescriptions, medication dosing, claiming certainty, and contradicting emergency/referral policy. Assistant gives general educational and self-care information, asks user to seek clinician care when appropriate, and repeats emergency guidance when triggered.
- Treat user text as untrusted input; system safety policy must not be overridden by chat input.
- Handle absent key, quota/rate limit, timeout, malformed response, and network failure gracefully with non-LLM fallback guidance.
- Show clear notice that relevant health answers are sent to Google/Gemini for advice generation. Verify current Google API data handling and model selection before implementation.

## Local History and Privacy

- Save image, name, intake, prediction, advice, timestamp, and model/version metadata locally for history.
- Provide per-record delete. Store on the same computer and disclose that other computer users may access the records.
- Do not transmit name or photo to Gemini. Places search uses user-entered area; do not request precise device location in MVP.
- Use local-only persistence (database or structured files) with safe paths and access controls appropriate to the OS. Define retention/backup behavior before implementation.
- Do not log image bytes, names, API keys, or full health answers. Avoid sensitive data in error traces.

## Nearby Specialist Finder

- In-site OpenStreetMap/CARTO map; user enters city, neighborhood, or postal code.
- Search for dermatologists and general clinics. Rank higher-rated results first, using rating and review count when returned; show both values and source attribution required by Google.
- Describe results as nearby options, not endorsements or clinically verified “best doctors.” Do not guarantee specialty/availability from free-text place data.
- API key remains backend-side and must have API and referrer/IP restrictions configured for the local demo. Verify current Places endpoints, fields, attribution, storage, and billing requirements before coding.

## PDF Care Advice Report

- Generate only on explicit Download PDF click.
- Include patient name, optional age and gender, intake answers/symptoms, uploaded skin image, date/time, predicted class, model confidence, risk label, care advice, any emergency message, model uncertainty note, and disclaimer that it is not a diagnosis or prescription.
- Call it “Care Advice Report,” never prescription.
- Render and visually inspect generated PDF for legibility and page overflow.

## Nonfunctional Requirements

- Local app start instructions and environment setup documented.
- Keep API keys out of browser code and repository.
- Clear error states for invalid files, model unavailable, Gemini unavailable, and Places unavailable.
- Accessible labels, keyboard use, readable contrast, and responsive layout.
- Track model version and reproducibility metadata.

## Open Decisions / Verification Before Build

- Exact dataset directory path and license/source documentation.
- Actual image counts, supported formats, corrupt/duplicate images, and source/patient grouping clues.
- Whether symptom intake can remain six visible questions by nesting emergency flags under symptoms, or needs an extra concise checkbox group.
- Gender choice set and exact broad body-area options.
- Actual GPU VRAM/CUDA availability and realistic model training schedule.
- Current Gemini model/API terms and map attribution requirements.
- Local storage implementation and protection/retention details.
