import time
import logging
from typing import Optional
from datetime import datetime, timedelta
from app.db.database import redis_client

logger = logging.getLogger(__name__)


class RateLimiter:
    """Rate limiter for HH API requests"""

    def __init__(
        self,
        max_requests_per_day: int = 100,
        max_requests_per_minute: int = 5,
        redis_prefix: str = "hh_api"
    ):
        """
        Initialize rate limiter

        Args:
            max_requests_per_day: Maximum requests per 24 hours (default: 100)
            max_requests_per_minute: Maximum requests per minute (default: 5)
            redis_prefix: Redis key prefix
        """
        self.max_requests_per_day = max_requests_per_day
        self.max_requests_per_minute = max_requests_per_minute
        self.redis_prefix = redis_prefix
        self.redis = redis_client

    def _get_daily_key(self) -> str:
        """Get Redis key for daily counter"""
        today = datetime.now().strftime("%Y-%m-%d")
        return f"{self.redis_prefix}:daily:{today}"

    def _get_minute_key(self) -> str:
        """Get Redis key for minute counter"""
        now = datetime.now()
        minute_key = now.strftime("%Y-%m-%d:%H:%M")
        return f"{self.redis_prefix}:minute:{minute_key}"

    def _get_last_request_key(self) -> str:
        """Get Redis key for last request timestamp"""
        return f"{self.redis_prefix}:last_request"

    def get_daily_usage(self) -> int:
        """Get current daily request count"""
        key = self._get_daily_key()
        count = self.redis.get(key)
        return int(count) if count else 0

    def get_minute_usage(self) -> int:
        """Get current minute request count"""
        key = self._get_minute_key()
        count = self.redis.get(key)
        return int(count) if count else 0

    def get_remaining_daily_quota(self) -> int:
        """Get remaining daily quota"""
        used = self.get_daily_usage()
        return max(0, self.max_requests_per_day - used)

    def can_make_request(self) -> tuple[bool, Optional[str]]:
        """
        Check if request can be made

        Returns:
            Tuple of (can_make_request, reason_if_not)
        """
        # Check daily limit
        daily_used = self.get_daily_usage()
        if daily_used >= self.max_requests_per_day:
            return False, f"Daily limit reached ({self.max_requests_per_day}/day). Try tomorrow."

        # Check minute limit
        minute_used = self.get_minute_usage()
        if minute_used >= self.max_requests_per_minute:
            return False, f"Rate limit reached ({self.max_requests_per_minute}/minute). Wait a moment."

        return True, None

    def increment_counters(self):
        """Increment request counters"""
        # Daily counter
        daily_key = self._get_daily_key()
        self.redis.incr(daily_key)
        # Expire at end of day
        seconds_until_midnight = (
            datetime.now().replace(hour=23, minute=59, second=59) - datetime.now()
        ).seconds
        self.redis.expire(daily_key, seconds_until_midnight + 60)

        # Minute counter
        minute_key = self._get_minute_key()
        self.redis.incr(minute_key)
        self.redis.expire(minute_key, 60)  # Expire after 1 minute

        # Last request timestamp
        last_request_key = self._get_last_request_key()
        self.redis.set(last_request_key, time.time())

    def wait_if_needed(self) -> float:
        """
        Wait if rate limit is reached

        Returns:
            Seconds waited
        """
        waited = 0.0
        max_retries = 10
        retry_count = 0

        while retry_count < max_retries:
            can_proceed, reason = self.can_make_request()

            if can_proceed:
                break

            if "Daily limit" in reason:
                logger.warning(f"❌ {reason}")
                raise Exception(reason)

            # Wait for minute limit
            logger.info(f"⏳ Rate limit reached. Waiting 60 seconds... ({reason})")
            time.sleep(60)
            waited += 60
            retry_count += 1

        if retry_count >= max_retries:
            raise Exception("Rate limit retry limit exceeded")

        return waited

    def get_stats(self) -> dict:
        """Get rate limiter statistics"""
        daily_used = self.get_daily_usage()
        minute_used = self.get_minute_usage()
        daily_remaining = self.get_remaining_daily_quota()

        last_request_key = self._get_last_request_key()
        last_request_time = self.redis.get(last_request_key)

        stats = {
            "daily": {
                "used": daily_used,
                "limit": self.max_requests_per_day,
                "remaining": daily_remaining,
                "percentage": (daily_used / self.max_requests_per_day * 100) if self.max_requests_per_day > 0 else 0
            },
            "minute": {
                "used": minute_used,
                "limit": self.max_requests_per_minute
            },
            "last_request": float(last_request_time) if last_request_time else None
        }

        return stats

    def reset_daily_counter(self):
        """Reset daily counter (admin only)"""
        key = self._get_daily_key()
        self.redis.delete(key)
        logger.info("Daily counter reset")


# Global rate limiter instance
rate_limiter = RateLimiter(
    max_requests_per_day=100,
    max_requests_per_minute=5
)
