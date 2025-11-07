from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.services.vacancy_service import VacancyService
import logging

logger = logging.getLogger(__name__)

router = Router()


class SearchStates(StatesGroup):
    """States for search flow"""
    waiting_for_query = State()
    waiting_for_area = State()


def format_vacancy(vacancy) -> str:
    """Format vacancy for display"""
    salary = ""
    if vacancy.salary_from or vacancy.salary_to:
        salary_parts = []
        if vacancy.salary_from:
            salary_parts.append(f"от {vacancy.salary_from:,}")
        if vacancy.salary_to:
            salary_parts.append(f"до {vacancy.salary_to:,}")
        salary = " ".join(salary_parts)
        if vacancy.salary_currency:
            salary += f" {vacancy.salary_currency}"
        salary = f"\n💰 {salary}"

    experience = f"\n📊 Опыт: {vacancy.experience}" if vacancy.experience else ""
    area = f"\n📍 {vacancy.area}" if vacancy.area else ""
    employer = f"\n🏢 {vacancy.employer}" if vacancy.employer else ""

    return (
        f"<b>{vacancy.name}</b>\n"
        f"{employer}"
        f"{area}"
        f"{salary}"
        f"{experience}\n"
        f"\n<a href='{vacancy.url}'>Открыть вакансию</a>\n"
        f"━━━━━━━━━━━━━━━━"
    )


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Handle /start command"""
    welcome_text = (
        "👋 Привет! Я помогу тебе отслеживать новые вакансии на HeadHunter.\n\n"
        "📌 Доступные команды:\n"
        "/search - Поиск вакансий\n"
        "/recent - Последние вакансии\n"
        "/quota - Статус API квоты\n"
        "/favorites - Избранное\n"
        "/help - Помощь\n\n"
        "Используй /search, чтобы начать поиск!"
    )
    await message.answer(welcome_text)


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Handle /help command"""
    help_text = (
        "ℹ️ <b>Как пользоваться ботом:</b>\n\n"
        "1️⃣ <b>/search</b> - Начать поиск вакансий\n"
        "   Введите запрос (например: 'python developer', 'data analyst')\n\n"
        "2️⃣ <b>/recent</b> - Показать последние найденные вакансии\n\n"
        "3️⃣ <b>/quota</b> - Проверить статус API квоты\n"
        "   (HeadHunter лимитирует до 100 запросов/день)\n\n"
        "4️⃣ <b>/favorites</b> - Показать избранные вакансии\n\n"
        "💡 <b>Примеры запросов:</b>\n"
        "• python разработчик\n"
        "• data analyst junior\n"
        "• backend developer\n"
        "• аналитик данных удаленно\n\n"
        "⚠️ <b>Об ограничениях:</b>\n"
        "HeadHunter API ограничивает ~100 запросов в день.\n"
        "Используйте /quota для проверки остатка.\n"
        "Бот использует кэширование для экономии запросов!"
    )
    await message.answer(help_text, parse_mode="HTML")


@router.message(Command("search"))
async def cmd_search(message: Message, state: FSMContext):
    """Handle /search command"""
    await message.answer(
        "🔍 Введите поисковый запрос:\n"
        "(например: 'python developer', 'data analyst')"
    )
    await state.set_state(SearchStates.waiting_for_query)


@router.message(SearchStates.waiting_for_query)
async def process_search_query(message: Message, state: FSMContext):
    """Process search query"""
    query = message.text.strip()

    if not query:
        await message.answer("❌ Запрос не может быть пустым. Попробуйте еще раз:")
        return

    # Ask for area
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🏙 Москва", callback_data="area:1"),
            InlineKeyboardButton(text="🌆 СПб", callback_data="area:2")
        ],
        [
            InlineKeyboardButton(text="🌍 Вся Россия", callback_data="area:113")
        ],
        [
            InlineKeyboardButton(text="➡️ Без фильтра", callback_data="area:none")
        ]
    ])

    await state.update_data(query=query)
    await message.answer(
        f"📍 Выберите регион для поиска:\n\nЗапрос: <b>{query}</b>",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("area:"))
async def process_area_selection(callback: CallbackQuery, state: FSMContext):
    """Process area selection"""
    area = callback.data.split(":")[1]
    if area == "none":
        area = None

    data = await state.get_data()
    query = data.get("query")

    await callback.message.edit_text(
        f"⏳ Ищу вакансии по запросу: <b>{query}</b>\n"
        f"Это может занять некоторое время...",
        parse_mode="HTML"
    )

    # Search vacancies
    db: Session = SessionLocal()
    service = VacancyService(db)

    try:
        # Save search history
        user_search = service.save_user_search(
            telegram_user_id=callback.from_user.id,
            search_text=query,
            area=area
        )

        # Fetch and save new vacancies
        new_vacancies = await service.fetch_and_save_vacancies(
            text=query,
            area=area,
            max_pages=3
        )

        # Link search with found vacancies
        if new_vacancies:
            service.link_search_results(user_search.id, new_vacancies)

        if not new_vacancies:
            await callback.message.edit_text(
                "😕 Новых вакансий не найдено.\n"
                "Попробуйте изменить запрос или проверить позже."
            )
        else:
            # Show first 5 vacancies
            response = f"✅ Найдено <b>{len(new_vacancies)}</b> новых вакансий!\n\n"

            for vacancy in new_vacancies[:5]:
                response += format_vacancy(vacancy) + "\n"

            if len(new_vacancies) > 5:
                response += f"\n... и еще {len(new_vacancies) - 5} вакансий"

            await callback.message.edit_text(response, parse_mode="HTML", disable_web_page_preview=True)

    except Exception as e:
        logger.error(f"Error during search: {e}")
        await callback.message.edit_text(
            "❌ Произошла ошибка при поиске вакансий.\n"
            "Попробуйте позже."
        )
    finally:
        await service.close()
        db.close()
        await state.clear()

    await callback.answer()


@router.message(Command("recent"))
async def cmd_recent(message: Message):
    """Handle /recent command"""
    db: Session = SessionLocal()
    service = VacancyService(db)

    try:
        vacancies = service.get_recent_vacancies(limit=5)

        if not vacancies:
            await message.answer(
                "📭 Пока нет сохраненных вакансий.\n"
                "Используйте /search для поиска вакансий."
            )
        else:
            response = "📋 <b>Последние вакансии:</b>\n\n"

            for vacancy in vacancies:
                response += format_vacancy(vacancy) + "\n"

            await message.answer(response, parse_mode="HTML", disable_web_page_preview=True)

    except Exception as e:
        logger.error(f"Error fetching recent vacancies: {e}")
        await message.answer("❌ Произошла ошибка при получении вакансий.")
    finally:
        db.close()


@router.message(Command("favorites"))
async def cmd_favorites(message: Message):
    """Handle /favorites command"""
    await message.answer(
        "⭐ Функция избранного будет доступна в следующей версии!"
    )


@router.message(Command("quota"))
async def cmd_quota(message: Message):
    """Handle /quota command - show API usage"""
    from app.services.rate_limiter import rate_limiter

    try:
        stats = rate_limiter.get_stats()

        daily = stats["daily"]
        remaining = daily["remaining"]
        used = daily["used"]
        limit = daily["limit"]
        percentage = daily["percentage"]

        # Create progress bar
        bar_length = 10
        filled = int((percentage / 100) * bar_length)
        bar = "█" * filled + "░" * (bar_length - filled)

        # Color emoji based on usage
        if percentage < 50:
            status_emoji = "🟢"
        elif percentage < 80:
            status_emoji = "🟡"
        else:
            status_emoji = "🔴"

        response = (
            f"{status_emoji} <b>Статус API квоты HeadHunter</b>\n\n"
            f"📊 Использовано сегодня: <b>{used}/{limit}</b> запросов\n"
            f"📈 Прогресс: {bar} {percentage:.1f}%\n"
            f"✅ Осталось: <b>{remaining}</b> запросов\n\n"
        )

        if percentage > 80:
            response += "⚠️ <b>Внимание:</b> Лимит почти исчерпан!\n"
        elif percentage > 90:
            response += "🔴 <b>Критично:</b> Лимит почти исчерпан!\nИспользуйте кэшированные данные.\n"

        response += "\n💡 Используйте /recent для просмотра сохраненных вакансий"

        await message.answer(response, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Error getting quota: {e}")
        await message.answer("❌ Ошибка при получении информации о квоте")
