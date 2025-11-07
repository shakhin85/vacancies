"""Test database connection"""
from app.db.database import SessionLocal, engine, redis_client
from app.models.vacancy import Base
from sqlalchemy import text


def test_postgresql():
    """Test PostgreSQL connection"""
    print("Testing PostgreSQL connection...")
    try:
        # Test connection
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"[OK] PostgreSQL connected: {version[:50]}...")

        # Test session
        db = SessionLocal()
        try:
            result = db.execute(text("SELECT COUNT(*) FROM vacancies"))
            count = result.fetchone()[0]
            print(f"[OK] Vacancies table accessible. Current records: {count}")
        finally:
            db.close()

        return True
    except Exception as e:
        print(f"[FAIL] PostgreSQL connection failed: {e}")
        return False


def test_redis():
    """Test Redis connection"""
    print("\nTesting Redis connection...")
    try:
        # Ping Redis
        redis_client.ping()
        print("[OK] Redis connected")

        # Test write/read
        redis_client.set("test_key", "test_value", ex=10)
        value = redis_client.get("test_key")
        print(f"[OK] Redis read/write works: {value}")

        return True
    except Exception as e:
        print(f"[FAIL] Redis connection failed: {e}")
        return False


def main():
    print("=" * 60)
    print("Database Connection Test")
    print("=" * 60)

    postgres_ok = test_postgresql()
    redis_ok = test_redis()

    print("\n" + "=" * 60)
    if postgres_ok and redis_ok:
        print("[SUCCESS] All connections successful!")
    else:
        print("[ERROR] Some connections failed. Check configuration.")
    print("=" * 60)


if __name__ == "__main__":
    main()
