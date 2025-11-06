from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.database import get_db
from app.services.vacancy_service import VacancyService
from pydantic import BaseModel
from datetime import datetime

router = APIRouter()


class VacancyResponse(BaseModel):
    """Vacancy response model"""
    hh_id: str
    name: str
    area: Optional[str]
    employer: Optional[str]
    salary_from: Optional[int]
    salary_to: Optional[int]
    salary_currency: Optional[str]
    experience: Optional[str]
    url: str
    published_at: Optional[datetime]

    class Config:
        from_attributes = True


class SearchRequest(BaseModel):
    """Search request model"""
    text: str
    area: Optional[str] = None
    max_pages: int = 2


@router.post("/search", response_model=List[VacancyResponse])
async def search_vacancies(
    request: SearchRequest,
    db: Session = Depends(get_db)
):
    """
    Search and save new vacancies from HH

    - **text**: Search query (e.g., "data analyst", "python developer")
    - **area**: Area ID (1 = Moscow, 2 = Saint Petersburg, etc.)
    - **max_pages**: Maximum pages to fetch (default: 2)
    """
    service = VacancyService(db)
    try:
        new_vacancies = await service.fetch_and_save_vacancies(
            text=request.text,
            area=request.area,
            max_pages=request.max_pages
        )
        return new_vacancies
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await service.close()


@router.get("/vacancies/recent", response_model=List[VacancyResponse])
def get_recent_vacancies(
    limit: int = 10,
    text: Optional[str] = None,
    area: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get recent vacancies from database

    - **limit**: Number of vacancies to return
    - **text**: Filter by text in vacancy name
    - **area**: Filter by area
    """
    service = VacancyService(db)
    vacancies = service.get_recent_vacancies(limit=limit, text=text, area=area)
    return vacancies


@router.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "ok", "message": "Service is running"}


@router.get("/quota")
def get_api_quota():
    """
    Get current API quota usage

    Returns information about HH API usage limits and remaining quota
    """
    from app.services.rate_limiter import rate_limiter

    stats = rate_limiter.get_stats()

    return {
        "status": "ok",
        "quota": {
            "daily": {
                "used": stats["daily"]["used"],
                "limit": stats["daily"]["limit"],
                "remaining": stats["daily"]["remaining"],
                "percentage_used": round(stats["daily"]["percentage"], 2)
            },
            "minute": {
                "used": stats["minute"]["used"],
                "limit": stats["minute"]["limit"]
            },
            "last_request_timestamp": stats["last_request"]
        },
        "warnings": []
    }


@router.post("/quota/reset")
def reset_quota(admin_key: str):
    """
    Reset daily quota counter (admin only)

    - **admin_key**: Admin authentication key
    """
    from app.services.rate_limiter import rate_limiter

    # Simple admin check - in production use proper auth
    if admin_key != "admin_reset_key_change_in_production":
        raise HTTPException(status_code=403, detail="Unauthorized")

    rate_limiter.reset_daily_counter()
    return {"status": "ok", "message": "Daily quota counter reset"}
