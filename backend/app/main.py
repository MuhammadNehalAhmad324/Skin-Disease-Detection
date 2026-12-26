"""
FastAPI Main Application
Skin Disease AI Assessment & Care Advisor Service
"""

import os
from pathlib import Path
from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.app.core.config import ALLOWED_ORIGINS, ARTIFACTS_DIR
from backend.app.api.assessment import router as assessment_router
from backend.app.api.chat import router as chat_router
from backend.app.api.history import router as history_router
from backend.app.api.places import router as places_router
from backend.app.api.report import router as report_router
from backend.app.api.auth import router as auth_router
from backend.app.api.doctor import router as doctor_router
from backend.app.api.appointments import router as appointments_router
from backend.app.api.admin import router as admin_router
from backend.app.services.auth_service import get_current_user
from backend.app.services.inference_service import load_inference_artifacts, _model

app = FastAPI(
    title="SkinSense - Personal Skin Health Companion",
    description="Educational AI prototype for 16-class skin pattern analysis, clinical risk assessment, and care guidance.",
    version="1.0.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def check_write_origin(request, call_next):
    # SameSite cookies are the primary CSRF defense; reject cross-origin writes too.
    if request.url.path.startswith("/api/") and request.method in {"POST","PUT","PATCH","DELETE"}:
        origin=request.headers.get("origin")
        if origin and origin not in ALLOWED_ORIGINS:
            from starlette.responses import JSONResponse
            return JSONResponse({"detail":"Cross-origin request rejected."},status_code=403)
    return await call_next(request)

# Include API Endpoints
app.include_router(assessment_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(history_router, prefix="/api")
app.include_router(places_router, prefix="/api")
app.include_router(report_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(doctor_router, prefix="/api")
app.include_router(appointments_router, prefix="/api")
app.include_router(admin_router, prefix="/api")

@app.on_event("startup")
def startup_event():
    """Initializes model and artifacts at server startup."""
    load_inference_artifacts()
    print("Application startup complete. Ready for local inference.")

@app.get("/api/health", tags=["Health"])
def health_check(user=Depends(get_current_user)):
    """Returns local system, model, and storage status."""
    return {
        "status": "healthy",
        "service": "Skin Disease AI Assessment API",
        "model_loaded": _model is not None,
        "artifacts_storage": str(ARTIFACTS_DIR.resolve()),
        "classes_count": 16
    }

# Serve Frontend SPA
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "public"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # Serve index.html for root and SPA routes
        index_file = FRONTEND_DIR / "index.html"
        requested_file = FRONTEND_DIR / full_path
        if full_path and requested_file.exists() and requested_file.is_file():
            return FileResponse(str(requested_file))
        if index_file.exists():
            return FileResponse(str(index_file))
        return {"message": "Frontend index.html not found"}
