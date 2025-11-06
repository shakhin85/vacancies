# 🎯 HH Vacancies Monitor

Система мониторинга вакансий с HeadHunter с Telegram-ботом и REST API.

## 🚀 Возможности

- ✅ Поиск вакансий через HeadHunter API
- ✅ Сохранение новых вакансий в PostgreSQL (без обновления существующих)
- ✅ Telegram-бот для взаимодействия с пользователем
- ✅ REST API на FastAPI
- ✅ Автоматический мониторинг новых вакансий по расписанию
- ✅ Кэширование через Redis (экономия API запросов)
- ✅ Rate limiting (защита от превышения лимитов HH API)
- ✅ Мониторинг квоты API
- ✅ История поисковых запросов

## 🚦 Важно: Лимиты API

HeadHunter API ограничивает **~100 запросов в день**.

Система автоматически:
- ✅ Отслеживает количество запросов
- ✅ Кэширует результаты (повторные запросы бесплатны)
- ✅ Показывает статус квоты через `/quota`
- ✅ Блокирует запросы при исчерпании лимита

📖 Подробнее: [API_LIMITS.md](API_LIMITS.md)

## 📦 Установка

### 1. Установите зависимости

```bash
# Установка зависимостей через uv
uv sync
```

### 2. Настройка окружения

Скопируйте `.env.example` в `.env`:

```bash
cp .env.example .env
```

Отредактируйте `.env`:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/vacancies_db

# Redis (обязательно для rate limiting!)
REDIS_URL=redis://localhost:6379/0

# Telegram Bot (получите токен у @BotFather)
TELEGRAM_BOT_TOKEN=your_bot_token_here

# Rate Limiting (необязательно, есть defaults)
HH_API_MAX_REQUESTS_PER_DAY=100
HH_API_MAX_REQUESTS_PER_MINUTE=5
```

### 3. Установите PostgreSQL и Redis

**Docker (рекомендуется):**
```bash
docker-compose up -d
```

Обновите `.env`:
```
DATABASE_URL=postgresql://vacancies_user:vacancies_pass@localhost:5432/vacancies_db
REDIS_URL=redis://localhost:6379/0
```

## 🏃 Запуск

**Все компоненты сразу:**
```bash
uv run python run_all.py
```

**Или по отдельности:**

```bash
# Терминал 1: Backend API
uv run python main.py

# Терминал 2: Telegram Bot
uv run python bot.py

# Терминал 3: Автоматический мониторинг (опционально)
uv run python -m app.services.scheduler
```

API будет доступен на http://localhost:8000
- Документация: http://localhost:8000/docs
- Проверка квоты: http://localhost:8000/api/v1/quota

## 📱 Использование Telegram-бота

Доступные команды:

- `/start` - Начало работы
- `/search` - Поиск вакансий (интерактивный режим)
- `/recent` - Показать последние найденные вакансии
- `/quota` - Проверить статус API квоты ⭐ **NEW!**
- `/favorites` - Избранные вакансии (скоро)
- `/help` - Помощь

**Пример использования:**
1. Отправьте `/search`
2. Введите запрос: `python developer`
3. Выберите регион: Москва / СПб / Вся Россия
4. Получите список новых вакансий!

**Проверка квоты:**
```
/quota

🟢 Статус API квоты HeadHunter

📊 Использовано сегодня: 25/100 запросов
📈 Прогресс: ██░░░░░░░░ 25.0%
✅ Осталось: 75 запросов
```

## 🔌 REST API

### Endpoints

**Поиск и сохранение вакансий:**
```http
POST /api/v1/search
Content-Type: application/json

{
  "text": "data analyst",
  "area": "1",
  "max_pages": 2
}
```

**Получить последние вакансии:**
```http
GET /api/v1/vacancies/recent?limit=10
```

**Проверить квоту API:**
```http
GET /api/v1/quota
```

**Health check:**
```http
GET /api/v1/health
```

## 🏗️ Архитектура

```
┌──────────────────────────────┐
│ Пользователь (Telegram)      │
└──────────────┬───────────────┘
               │
┌──────────────▼──────────────┐
│ Telegram Bot (aiogram)      │
└──────────────┬──────────────┘
               │
┌──────────────▼──────────────┐
│ Backend (FastAPI)           │
│ • Vacancy Service           │
│ • HH API Integration        │
│ • Rate Limiter              │
└──────────────┬──────────────┘
               │
    ┌──────────┼──────────┐
    │          │          │
┌───▼───┐ ┌───▼───┐ ┌───▼────┐
│ HH API│ │Postgres│ │ Redis  │
│(cached)│ │        │ │(quota) │
└───────┘ └────────┘ └────────┘
```

## 📁 Структура проекта

```
vacancies/
├── app/
│   ├── api/              # FastAPI routes
│   ├── bot/              # Telegram bot handlers
│   ├── core/             # Configuration
│   ├── db/               # Database setup
│   ├── models/           # SQLAlchemy models
│   └── services/         # Business logic
│       ├── hh_service.py       # HH API + cache + rate limit
│       ├── vacancy_service.py  # Vacancy management
│       ├── scheduler.py        # Automated monitoring
│       └── rate_limiter.py     # Rate limiting logic
├── main.py              # FastAPI app
├── bot.py               # Telegram bot
├── run_all.py           # Run all components
├── API_LIMITS.md        # Rate limiting docs
└── pyproject.toml       # Dependencies
```

## 🔧 Настройка автоматического мониторинга

Отредактируйте `app/services/scheduler.py`:

```python
queries = [
    {"text": "python developer", "area": "1"},  # Москва
    {"text": "data analyst", "area": None},     # Вся Россия
]
```

⚠️ **Важно:** Планировщик потребляет квоту!
- 1 запрос = ~8-15 API calls
- С интервалом 30 минут = ~48 циклов/день
- Расчет: 2 запроса × 48 циклов = ~96 API calls/день

💡 **Рекомендация:**
- 1-2 запроса в планировщике
- Интервал 60+ минут
- Или уменьшите `max_pages` в коде

Подробнее: [API_LIMITS.md](API_LIMITS.md)

## 📊 Коды регионов HH

- `1` - Москва
- `2` - Санкт-Петербург
- `113` - Россия
- Полный список: https://api.hh.ru/areas

## ⚠️ Решение проблем

**Ошибка подключения к БД:**
- Убедитесь, что PostgreSQL запущен
- Проверьте `DATABASE_URL` в `.env`

**Бот не отвечает:**
- Проверьте `TELEGRAM_BOT_TOKEN` в `.env`
- Убедитесь, что токен правильный

**"API limit reached" / Нет вакансий:**
- HeadHunter ограничивает ~100 запросов/день
- Проверьте квоту: `/quota` в боте или `GET /api/v1/quota`
- Используйте `/recent` для просмотра сохраненных вакансий (не тратит квоту!)
- Подробнее: [API_LIMITS.md](API_LIMITS.md)

**Redis не подключается:**
- Rate limiting требует Redis!
- Запустите: `docker run -p 6379:6379 redis`
- Проверьте `REDIS_URL` в `.env`

## 🛠️ Разработка

```bash
# Установка с dev-зависимостями
uv sync --dev

# Запуск с автоперезагрузкой
DEBUG=true uv run python main.py
```

## 📝 TODO

- [x] Rate limiting и защита от лимитов API
- [x] Кэширование запросов
- [x] Мониторинг квоты
- [ ] Добавить функцию избранного
- [ ] Уведомления о новых вакансиях в Telegram
- [ ] Фильтры по зарплате и опыту
- [ ] Экспорт вакансий в CSV/Excel
- [ ] Аналитика и визуализация
- [ ] Docker Compose для всего стека

## 📄 Лицензия

MIT

---

💡 **Pro Tip:** Используйте кэш и `/recent` для экономии API запросов!

Создано для отслеживания вакансий на рынке труда 🎯
