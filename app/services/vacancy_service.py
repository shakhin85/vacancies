from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from app.models.vacancy import Vacancy, UserSearch, UserFavorite, SearchResult
from app.services.hh_service import HeadHunterService
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class VacancyService:
    """Service for managing vacancies in database"""

    def __init__(self, db: Session):
        self.db = db
        self.hh_service = HeadHunterService()

    async def fetch_and_save_vacancies(
        self,
        text: str,
        area: Optional[str] = None,
        max_pages: int = 5
    ) -> List[Vacancy]:
        """
        Fetch vacancies from HH and save new ones to database

        Args:
            text: Search query
            area: Area ID
            max_pages: Maximum number of pages to fetch

        Returns:
            List of new vacancies
        """
        new_vacancies = []

        for page in range(max_pages):
            try:
                result = await self.hh_service.search_vacancies(
                    text=text,
                    area=area,
                    page=page,
                    per_page=100
                )

                items = result.get("items", [])
                if not items:
                    break

                for item in items:
                    # Check if vacancy already exists
                    existing = self.db.query(Vacancy).filter(
                        Vacancy.hh_id == item.get("id")
                    ).first()

                    if existing:
                        # Skip existing vacancies (no update as per requirements)
                        continue

                    # Parse and save new vacancy
                    vacancy_data = self.hh_service.parse_vacancy(item)

                    # Get full details for new vacancy
                    try:
                        details = await self.hh_service.get_vacancy_details(item.get("id"))
                        vacancy_data["description"] = details.get("description")
                        vacancy_data["key_skills"] = [
                            skill.get("name") for skill in details.get("key_skills", [])
                        ]
                    except Exception as e:
                        logger.warning(f"Could not fetch details for {item.get('id')}: {e}")

                    vacancy = Vacancy(**vacancy_data)
                    self.db.add(vacancy)
                    new_vacancies.append(vacancy)

                self.db.commit()

            except Exception as e:
                logger.error(f"Error fetching page {page}: {e}")
                self.db.rollback()
                break

        return new_vacancies

    def get_recent_vacancies(
        self,
        limit: int = 10,
        text: Optional[str] = None,
        area: Optional[str] = None
    ) -> List[Vacancy]:
        """
        Get recent vacancies from database

        Args:
            limit: Number of vacancies to return
            text: Filter by text in name
            area: Filter by area

        Returns:
            List of vacancies
        """
        query = self.db.query(Vacancy).filter(Vacancy.is_active == True)

        if text:
            query = query.filter(Vacancy.name.ilike(f"%{text}%"))

        if area:
            query = query.filter(Vacancy.area == area)

        return query.order_by(desc(Vacancy.published_at)).limit(limit).all()

    def save_user_search(self, telegram_user_id: int, search_text: str, area: Optional[str] = None) -> UserSearch:
        """Save user search query and return the search object"""
        user_search = UserSearch(
            telegram_user_id=telegram_user_id,
            search_text=search_text,
            area=area
        )
        self.db.add(user_search)
        self.db.commit()
        self.db.refresh(user_search)
        return user_search

    def add_to_favorites(self, telegram_user_id: int, vacancy_hh_id: str) -> bool:
        """
        Add vacancy to user favorites

        Returns:
            True if added, False if already exists
        """
        existing = self.db.query(UserFavorite).filter(
            and_(
                UserFavorite.telegram_user_id == telegram_user_id,
                UserFavorite.vacancy_hh_id == vacancy_hh_id
            )
        ).first()

        if existing:
            return False

        favorite = UserFavorite(
            telegram_user_id=telegram_user_id,
            vacancy_hh_id=vacancy_hh_id
        )
        self.db.add(favorite)
        self.db.commit()
        return True

    def get_user_favorites(self, telegram_user_id: int) -> List[Vacancy]:
        """Get user's favorite vacancies"""
        favorites = self.db.query(UserFavorite).filter(
            UserFavorite.telegram_user_id == telegram_user_id
        ).all()

        vacancy_ids = [f.vacancy_hh_id for f in favorites]

        return self.db.query(Vacancy).filter(
            Vacancy.hh_id.in_(vacancy_ids)
        ).order_by(desc(Vacancy.published_at)).all()

    def link_search_results(self, search_id: int, vacancies: List[Vacancy]):
        """Link search with found vacancies"""
        for vacancy in vacancies:
            search_result = SearchResult(
                search_id=search_id,
                vacancy_id=vacancy.id
            )
            self.db.add(search_result)
        self.db.commit()

    def get_search_results(self, search_id: int) -> List[Vacancy]:
        """Get vacancies for a specific search"""
        search_results = self.db.query(SearchResult).filter(
            SearchResult.search_id == search_id
        ).all()

        vacancy_ids = [sr.vacancy_id for sr in search_results]

        return self.db.query(Vacancy).filter(
            Vacancy.id.in_(vacancy_ids)
        ).order_by(desc(Vacancy.published_at)).all()

    async def close(self):
        """Close HH service client"""
        await self.hh_service.close()
