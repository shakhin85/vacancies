from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings"""

    # Database
    database_url: str = "postgresql://user:password@localhost:5432/vacancies_db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Telegram
    telegram_bot_token: str
    telegram_admin_ids: List[int] = []
    telegram_proxy_url: str | None = None  # Example: "http://proxy.example.com:8080" or "socks5://127.0.0.1:1080"
    telegram_use_local_server: bool = False
    telegram_local_server_url: str = "http://localhost:8081"

    # HeadHunter API
    hh_api_base_url: str = "https://api.hh.ru"

    # Application
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = False

    # Monitoring
    check_interval_minutes: int = 30

    # Rate Limiting
    hh_api_max_requests_per_day: int = 100
    hh_api_max_requests_per_minute: int = 5
    hh_api_cache_ttl_seconds: int = 3600

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
