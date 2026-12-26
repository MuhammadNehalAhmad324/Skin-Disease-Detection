from fastapi import APIRouter, Query, HTTPException, Depends
from backend.app.models.schemas import PlacesResponse
from backend.app.services.places_service import search_nearby_specialists
from backend.app.services.auth_service import get_current_user

router = APIRouter(prefix="/places", tags=["Specialist Finder"])

@router.get("", response_model=PlacesResponse)
async def get_nearby_specialists(
    location: str = Query(..., description="User-entered city, zip code, or neighborhood", min_length=2),
    user=Depends(get_current_user)
):
    """
    Finds nearby dermatologists and skin clinics using local specialist listings.
    Ranks higher-rated options first and displays attribution.
    """
    if not location or location.strip() == "":
        raise HTTPException(status_code=400, detail="Location query cannot be empty.")
    return await search_nearby_specialists(location)
