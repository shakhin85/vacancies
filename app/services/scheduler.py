import asyncio
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.services.vacancy_service import VacancyService
from app.core.config import settings

logger = logging.getLogger(__name__)


class VacancyMonitor:
    """Automated vacancy monitoring service"""

    def __init__(self, search_queries: list = None):
        """
        Initialize vacancy monitor

        Args:
            search_queries: List of dicts with 'text' and optional 'area' keys
                           Example: [{"text": "python developer", "area": "1"}]
        """
        self.scheduler = AsyncIOScheduler()
        self.search_queries = search_queries or [
            {"text": "python developer", "area": None},
            {"text": "data analyst", "area": None},
        ]

    async def check_new_vacancies(self):
        """Check for new vacancies based on predefined queries"""
        logger.info("Starting scheduled vacancy check...")

        db: Session = SessionLocal()
        service = VacancyService(db)

        try:
            total_new = 0

            for query in self.search_queries:
                text = query.get("text")
                area = query.get("area")

                logger.info(f"Checking vacancies for: {text} (area: {area})")

                new_vacancies = await service.fetch_and_save_vacancies(
                    text=text,
                    area=area,
                    max_pages=2
                )

                count = len(new_vacancies)
                total_new += count

                logger.info(f"Found {count} new vacancies for '{text}'")

            logger.info(f"Vacancy check completed. Total new vacancies: {total_new}")

        except Exception as e:
            logger.error(f"Error during scheduled check: {e}")
        finally:
            await service.close()
            db.close()

    def start(self):
        """Start the scheduler"""
        # Add job to check vacancies periodically
        self.scheduler.add_job(
            self.check_new_vacancies,
            trigger=IntervalTrigger(minutes=settings.check_interval_minutes),
            id="vacancy_check",
            name="Check new vacancies",
            replace_existing=True
        )

        self.scheduler.start()
        logger.info(
            f"Vacancy monitor started. "
            f"Checking every {settings.check_interval_minutes} minutes."
        )

    def stop(self):
        """Stop the scheduler"""
        self.scheduler.shutdown()
        logger.info("Vacancy monitor stopped.")

    def add_search_query(self, text: str, area: str = None):
        """
        Add new search query to monitor

        Args:
            text: Search query text
            area: Area ID (optional)
        """
        query = {"text": text, "area": area}
        if query not in self.search_queries:
            self.search_queries.append(query)
            logger.info(f"Added search query: {text} (area: {area})")

    def remove_search_query(self, text: str):
        """Remove search query from monitoring"""
        self.search_queries = [
            q for q in self.search_queries if q.get("text") != text
        ]
        logger.info(f"Removed search query: {text}")


async def run_monitor():
    """Run the vacancy monitor as standalone service"""
    # Example search queries - customize as needed
    queries = [
        {"text": "python developer", "area": "1"},  # Moscow
        {"text": "data analyst", "area": None},     # All regions
        {"text": "backend developer", "area": "2"}, # Saint Petersburg
    ]

    monitor = VacancyMonitor(search_queries=queries)
    monitor.start()

    try:
        # Keep running
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down monitor...")
        monitor.stop()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    asyncio.run(run_monitor())
