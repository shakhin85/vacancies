"""Test HeadHunter API integration"""
import asyncio
from app.services.hh_service import HeadHunterService
from app.services.vacancy_service import VacancyService
from app.db.database import SessionLocal


async def test_hh_search():
    """Test HeadHunter API search"""
    print("=" * 60)
    print("Testing HeadHunter API Integration")
    print("=" * 60)

    hh_service = HeadHunterService()

    try:
        print("\n[1] Testing API search for 'python developer'...")
        result = await hh_service.search_vacancies(
            text="python developer",
            area="1",  # Moscow
            per_page=5
        )

        found = result.get("found", 0)
        items = result.get("items", [])

        print(f"[OK] Found {found} total vacancies")
        print(f"[OK] Retrieved {len(items)} vacancies in response")

        if items:
            print("\n[2] Sample vacancy:")
            vacancy = items[0]
            print(f"  - Name: {vacancy.get('name')}")
            print(f"  - Employer: {vacancy['employer'].get('name') if vacancy.get('employer') else 'N/A'}")
            print(f"  - Area: {vacancy['area'].get('name') if vacancy.get('area') else 'N/A'}")

            salary = vacancy.get('salary')
            if salary:
                salary_from = salary.get('from', 'N/A')
                salary_to = salary.get('to', 'N/A')
                currency = salary.get('currency', '')
                print(f"  - Salary: {salary_from} - {salary_to} {currency}")
            else:
                print(f"  - Salary: Not specified")

        print("\n[SUCCESS] HeadHunter API is working!")

    except Exception as e:
        print(f"\n[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await hh_service.close()

    print("=" * 60)


async def test_vacancy_service():
    """Test VacancyService (fetch and save)"""
    print("\n" + "=" * 60)
    print("Testing VacancyService (DB integration)")
    print("=" * 60)

    db = SessionLocal()
    service = VacancyService(db)

    try:
        print("\n[1] Fetching and saving vacancies to database...")
        new_vacancies = await service.fetch_and_save_vacancies(
            text="python junior",
            area="1",
            max_pages=1
        )

        print(f"[OK] Saved {len(new_vacancies)} new vacancies to database")

        print("\n[2] Getting recent vacancies from DB...")
        recent = service.get_recent_vacancies(limit=3)
        print(f"[OK] Retrieved {len(recent)} recent vacancies")

        if recent:
            print("\nSample from DB:")
            for i, v in enumerate(recent[:3], 1):
                print(f"  {i}. {v.name} - {v.employer or 'No employer'}")

        print("\n[SUCCESS] VacancyService is working!")

    except Exception as e:
        print(f"\n[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await service.close()
        db.close()

    print("=" * 60)


async def main():
    print("\n")
    await test_hh_search()
    await test_vacancy_service()
    print("\n[DONE] All tests completed!\n")


if __name__ == "__main__":
    asyncio.run(main())
