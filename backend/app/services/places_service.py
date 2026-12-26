"""Local specialist listings used by the in-site map."""
import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parents[3] / "data" / "doctors.json"

def search_nearby_specialists(location: str):
    try:
        records = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        records = []
    q = (location or "Lahore").lower()
    results = [r for r in records if q in f"{r['name']} {r['address']}".lower() or q == "lahore"]
    return {"results": results, "is_fallback": False, "query": location, "disclaimer": "Listings are informational, not an endorsement.", "attribution": "© OpenStreetMap contributors © CARTO"}
