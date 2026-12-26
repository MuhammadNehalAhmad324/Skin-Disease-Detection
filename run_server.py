"""
Launcher for Skin Disease AI Assessment & Care Advisor
Runs the FastAPI web server with Uvicorn.
Accessible at: http://127.0.0.1:8000
"""

import os
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import uvicorn
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", 8000))
    print("=" * 60)
    print("  DermAssist AI - Skin Disease Assessment Application")
    print(f"  Starting local server at: http://{host}:{port}")
    print("=" * 60)
    uvicorn.run("backend.app.main:app", host=host, port=port, reload=False)
