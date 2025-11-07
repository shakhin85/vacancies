from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime, timezone, timedelta

Base = declarative_base()

# Moscow timezone (UTC+3)
MOSCOW_TZ = timezone(timedelta(hours=3))

def moscow_now():
    """Get current time in Moscow timezone"""
    return datetime.now(MOSCOW_TZ)


class Vacancy(Base):
    """Vacancy model for storing HH.ru vacancies"""
    __tablename__ = "vacancies"

    id = Column(Integer, primary_key=True, index=True)
    hh_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    area = Column(String)  # City/Region
    employer = Column(String)
    employer_id = Column(String)
    salary_from = Column(Integer, nullable=True)
    salary_to = Column(Integer, nullable=True)
    salary_currency = Column(String, nullable=True)
    experience = Column(String)
    employment = Column(String)
    schedule = Column(String)
    description = Column(Text)
    key_skills = Column(JSON)  # List of skills
    url = Column(String)
    published_at = Column(DateTime)
    created_at = Column(DateTime, default=moscow_now)
    updated_at = Column(DateTime, default=moscow_now, onupdate=moscow_now)
    is_active = Column(Boolean, default=True)

    def __repr__(self):
        return f"<Vacancy(hh_id={self.hh_id}, name={self.name})>"


class UserSearch(Base):
    """User search queries history"""
    __tablename__ = "user_searches"

    id = Column(Integer, primary_key=True, index=True)
    telegram_user_id = Column(Integer, nullable=False, index=True)
    search_text = Column(String, nullable=False)
    area = Column(String)
    created_at = Column(DateTime, default=moscow_now)

    def __repr__(self):
        return f"<UserSearch(user_id={self.telegram_user_id}, text={self.search_text})>"


class UserFavorite(Base):
    """User favorite vacancies"""
    __tablename__ = "user_favorites"

    id = Column(Integer, primary_key=True, index=True)
    telegram_user_id = Column(Integer, nullable=False, index=True)
    vacancy_hh_id = Column(String, nullable=False)
    created_at = Column(DateTime, default=moscow_now)

    def __repr__(self):
        return f"<UserFavorite(user_id={self.telegram_user_id}, vacancy={self.vacancy_hh_id})>"


class SearchResult(Base):
    """Many-to-many relationship between searches and vacancies"""
    __tablename__ = "search_results"

    id = Column(Integer, primary_key=True, index=True)
    search_id = Column(Integer, ForeignKey("user_searches.id"), nullable=False, index=True)
    vacancy_id = Column(Integer, ForeignKey("vacancies.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=moscow_now)

    def __repr__(self):
        return f"<SearchResult(search_id={self.search_id}, vacancy_id={self.vacancy_id})>"
