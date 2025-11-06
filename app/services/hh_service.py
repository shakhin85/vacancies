import httpx
import json
import hashlib
from typing import Optional, Dict, List
from datetime import datetime
from app.core.config import settings
from app.services.rate_limiter import rate_limiter
from app.db.database import redis_client
import logging

logger = logging.getLogger(__name__)


class HeadHunterService:
    """Service for interacting with HeadHunter API"""

    def __init__(self):
        self.base_url = settings.hh_api_base_url
        self.client = httpx.AsyncClient(timeout=30.0)
        self.rate_limiter = rate_limiter
        self.redis = redis_client
        self.cache_ttl = 3600  # Cache for 1 hour

    def _get_cache_key(self, prefix: str, params: dict) -> str:
        """Generate cache key from parameters"""
        param_str = json.dumps(params, sort_keys=True)
        hash_obj = hashlib.md5(param_str.encode())
        return f"hh_cache:{prefix}:{hash_obj.hexdigest()}"

    def _get_from_cache(self, cache_key: str) -> Optional[Dict]:
        """Get data from cache"""
        try:
            cached_data = self.redis.get(cache_key)
            if cached_data:
                logger.info(f"✅ Cache hit for {cache_key[:50]}...")
                return json.loads(cached_data)
        except Exception as e:
            logger.warning(f"Cache read error: {e}")
        return None

    def _set_cache(self, cache_key: str, data: Dict, ttl: int = None):
        """Save data to cache"""
        try:
            ttl = ttl or self.cache_ttl
            self.redis.setex(cache_key, ttl, json.dumps(data))
            logger.info(f"💾 Cached data for {cache_key[:50]}... (TTL: {ttl}s)")
        except Exception as e:
            logger.warning(f"Cache write error: {e}")

    async def search_vacancies(
        self,
        text: str,
        area: Optional[str] = None,
        page: int = 0,
        per_page: int = 20,
        period: int = 30,  # Last N days
        only_with_salary: bool = False,
        use_cache: bool = True
    ) -> Dict:
        """
        Search vacancies on HeadHunter

        Args:
            text: Search query
            area: Area ID (1 = Moscow, 2 = Saint Petersburg)
            page: Page number
            per_page: Results per page (max 100)
            period: Search period in days
            only_with_salary: Show only vacancies with salary
            use_cache: Use cached results if available

        Returns:
            Dict with vacancies data
        """
        params = {
            "text": text,
            "page": page,
            "per_page": per_page,
            "period": period,
        }

        if area:
            params["area"] = area

        if only_with_salary:
            params["only_with_salary"] = "true"

        # Check cache first
        if use_cache:
            cache_key = self._get_cache_key("vacancies", params)
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return cached_result

        # Check rate limit
        can_proceed, reason = self.rate_limiter.can_make_request()
        if not can_proceed:
            logger.warning(f"⚠️ Rate limit check failed: {reason}")
            # Return empty result instead of raising error
            stats = self.rate_limiter.get_stats()
            raise Exception(
                f"API limit reached: {reason}\n"
                f"Daily usage: {stats['daily']['used']}/{stats['daily']['limit']}\n"
                f"Try again later or use cached data."
            )

        try:
            # Log quota usage
            stats = self.rate_limiter.get_stats()
            logger.info(
                f"📊 API Quota: {stats['daily']['used']}/{stats['daily']['limit']} "
                f"({stats['daily']['remaining']} remaining)"
            )

            # Make request
            response = await self.client.get(f"{self.base_url}/vacancies", params=params)

            # Handle rate limit response
            if response.status_code == 429:
                logger.error("❌ HH API returned 429 (Too Many Requests)")
                raise Exception(
                    "HeadHunter API rate limit exceeded. "
                    "The service will automatically retry later."
                )

            response.raise_for_status()
            result = response.json()

            # Increment counter after successful request
            self.rate_limiter.increment_counters()

            # Cache the result
            if use_cache:
                self._set_cache(cache_key, result)

            return result

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.error("❌ Rate limit exceeded on HH API")
                raise Exception(
                    "HeadHunter API rate limit exceeded. "
                    "Please try again in a few minutes."
                )
            logger.error(f"HTTP error fetching vacancies: {e}")
            raise
        except httpx.HTTPError as e:
            logger.error(f"Error fetching vacancies: {e}")
            raise

    async def get_vacancy_details(self, vacancy_id: str, use_cache: bool = True) -> Dict:
        """
        Get detailed information about specific vacancy

        Args:
            vacancy_id: HH vacancy ID
            use_cache: Use cached results if available

        Returns:
            Dict with vacancy details
        """
        # Check cache first
        if use_cache:
            cache_key = f"hh_cache:vacancy:{vacancy_id}"
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return cached_result

        # Check rate limit
        can_proceed, reason = self.rate_limiter.can_make_request()
        if not can_proceed:
            logger.warning(f"⚠️ Rate limit for vacancy details: {reason}")
            raise Exception(f"API limit reached: {reason}")

        try:
            stats = self.rate_limiter.get_stats()
            logger.info(
                f"📊 Fetching vacancy details (Quota: {stats['daily']['remaining']} remaining)"
            )

            response = await self.client.get(f"{self.base_url}/vacancies/{vacancy_id}")

            if response.status_code == 429:
                logger.error("❌ HH API returned 429 for vacancy details")
                raise Exception("HeadHunter API rate limit exceeded")

            response.raise_for_status()
            result = response.json()

            # Increment counter
            self.rate_limiter.increment_counters()

            # Cache with longer TTL for vacancy details (24 hours)
            if use_cache:
                self._set_cache(f"hh_cache:vacancy:{vacancy_id}", result, ttl=86400)

            return result

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.error("❌ Rate limit exceeded on HH API")
                raise Exception("HeadHunter API rate limit exceeded")
            logger.error(f"HTTP error fetching vacancy {vacancy_id}: {e}")
            raise
        except httpx.HTTPError as e:
            logger.error(f"Error fetching vacancy {vacancy_id}: {e}")
            raise

    async def get_areas(self) -> List[Dict]:
        """
        Get list of all available areas/regions

        Returns:
            List of areas
        """
        try:
            response = await self.client.get(f"{self.base_url}/areas")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Error fetching areas: {e}")
            raise

    def parse_vacancy(self, vacancy_data: Dict) -> Dict:
        """
        Parse vacancy data from HH API response

        Args:
            vacancy_data: Raw vacancy data from API

        Returns:
            Parsed vacancy data
        """
        salary = vacancy_data.get("salary")
        employer = vacancy_data.get("employer", {})
        area = vacancy_data.get("area", {})

        return {
            "hh_id": vacancy_data.get("id"),
            "name": vacancy_data.get("name"),
            "area": area.get("name"),
            "employer": employer.get("name"),
            "employer_id": employer.get("id"),
            "salary_from": salary.get("from") if salary else None,
            "salary_to": salary.get("to") if salary else None,
            "salary_currency": salary.get("currency") if salary else None,
            "experience": vacancy_data.get("experience", {}).get("name"),
            "employment": vacancy_data.get("employment", {}).get("name"),
            "schedule": vacancy_data.get("schedule", {}).get("name"),
            "url": vacancy_data.get("alternate_url"),
            "published_at": datetime.fromisoformat(
                vacancy_data.get("published_at").replace("Z", "+00:00")
            ) if vacancy_data.get("published_at") else None,
        }

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
