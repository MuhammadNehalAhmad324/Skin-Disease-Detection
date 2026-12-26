# Product Vision

## Summary

Build a local-demo, educational skin-image assessment application that classifies an uploaded skin photo into one of 16 dataset classes, gathers brief intake context, presents cautious care guidance, and offers local history, a downloadable care advice report, and nearby care options. The product is an informational prototype, not a diagnostic or prescribing tool.

## Users

- A person testing a skin concern in a student project demonstration.
- A project reviewer evaluating an image-classification model and its user-facing safety flow.

## Goals

- Demonstrate a transfer-learning image classifier on the collected 16-class dataset.
- Make the photo, short intake form, result, and assistant available in one concise flow.
- Explain uncertainty and care-seeking guidance clearly.
- Keep records on the demo computer and let users delete them.
- Generate a PDF care advice report only when the user selects Download PDF.
- Find nearby dermatologists and general clinics through local listings, showing rating and contact details.

## Out of Scope / Safety Boundaries

- No diagnosis, prescription, or claim that a person is safe based on a low-risk result.
- No claim of clinical validation or medical-grade accuracy.
- No automated treatment decisions.
- No cloud deployment in the first demo.
- No sending the patient name or uploaded image to Gemini.

## Dataset Classes

Use all 16 folders confirmed by the latest screenshot:

`acne`, `cellulitis`, `dark_spots or Hyperpigmentation`, `Eczema`, `Herpes`, `Impetigo`, `normal`, `Psoriasis`, `Rashes`, `Ringworm`, `Rosacea`, `Scabies`, `skin_cancer`, `urticaria_hives`, `Vitiligo`, `wrinkle`.

Folder spellings and capitalization are labels to normalize explicitly in the data manifest; do not create extra classes from spelling variants.

## Core User Flow

1. User opens the local app and sees a short privacy and educational-use notice.
2. User uploads a skin image. The image preview appears.
3. A short six-question intake form appears directly below the image on the same page. Name is required for the local record/report; age group, gender, symptoms, affected area, duration, recent change, and urgent symptom details are optional as specified in the requirements.
4. User submits. The backend validates the file, checks image quality where practical, runs the CNN, calculates a class-based risk label, and checks emergency symptom answers.
5. Results show predicted class, model score clearly described as model confidence (not certainty), risk label, uncertainty caveats, care guidance, and the non-diagnosis/non-prescription disclaimer.
6. Gemini assistant explains the result and answers follow-up questions within fixed safety boundaries. No name or image is sent.
7. Assessment details and image are saved locally for history. User can view or delete a record.
8. User may find nearby dermatologists and general clinics by entering an area, or download a PDF care advice report on demand.

## Risk Policy (Product-Provided, Not Clinically Validated)

- High: `skin_cancer`, `cellulitis`.
- Medium: `herpes`, `impetigo`, `scabies`, `urticaria_hives`, `ringworm`, `psoriasis`, `eczema`, `rashes`.
- Low: `acne`, `rosacea`, `vitiligo`, `dark_spots or Hyperpigmentation`, `wrinkle`, `normal`.

An emergency message is a separate safety overlay and never gets suppressed by the class label. Trigger it for trouble breathing, facial/lip swelling, rapidly spreading redness with fever, rash near the eyes, or heavy bleeding. Do not present low-risk as reassurance that the user is safe.

## MVP Milestones and Timing

Target first demo: three days from the planning discussion. Treat this as a time constraint, not a promise of clinical readiness. Prioritize a usable end-to-end demo with a baseline model; benchmark/final model selection and external integrations may be represented as staged milestones if time is limited.

1. Data audit and model baseline.
2. Local upload, intake, prediction, result and safety flow.
3. Gemini assistant and local history.
4. On-demand PDF and in-site specialist finder.

## Dataset Counts (Unverified Screenshot Estimates)

Folder property screenshots showed file counts summing to about 19,656. Treat these only as rough file counts, not verified image counts. Inspect actual files, formats, corrupt files, duplicates, labels, and class balance before training.
