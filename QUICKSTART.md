# 🚀 Быстрый старт

## Шаг 1: Настройка окружения

1. **Создайте файл `.env`:**
   ```bash
   copy .env.example .env
   ```

2. **Получите токен Telegram бота:**
   - Откройте Telegram и найдите @BotFather
   - Отправьте `/newbot`
   - Следуйте инструкциям и получите токен
   - Скопируйте токен в `.env`:
     ```
     TELEGRAM_BOT_TOKEN=your_token_here
     ```

3. **Запустите базы данных (выберите один вариант):**

   **Вариант A: Через Docker (рекомендуется):**
   ```bash
   docker-compose up -d
   ```

   Обновите `.env`:
   ```
   DATABASE_URL=postgresql://vacancies_user:vacancies_pass@localhost:5432/vacancies_db
   REDIS_URL=redis://localhost:6379/0
   ```

   **Вариант B: Локальная установка:**
   - Установите PostgreSQL и Redis вручную
   - Создайте базу данных `vacancies_db`
   - Обновите `DATABASE_URL` в `.env`

## Шаг 2: Запуск приложения

**Простой способ - все компоненты сразу:**
```bash
uv run python run_all.py
```

**Или запустите компоненты отдельно:**

Терминал 1 - Backend API:
```bash
uv run python main.py
```

Терминал 2 - Telegram Bot:
```bash
uv run python bot.py
```

Терминал 3 - Автоматический мониторинг (опционально):
```bash
uv run python -m app.services.scheduler
```

## Шаг 3: Проверка работы

1. **Проверьте API:**
   - Откройте http://localhost:8000
   - Документация: http://localhost:8000/docs
   - **Проверьте квоту:** http://localhost:8000/api/v1/quota

2. **Проверьте Telegram бота:**
   - Найдите вашего бота в Telegram
   - Отправьте `/start`
   - **Проверьте квоту:** `/quota` ⭐
   - Попробуйте `/search`

## 🎯 Примеры использования

### Через Telegram бота:

1. `/search` - начать поиск
2. Введите: `python developer`
3. Выберите регион: Москва
4. Получите список вакансий!

### Через API:

```bash
# Поиск вакансий
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"text": "data analyst", "area": "1", "max_pages": 2}'

# Последние вакансии
curl http://localhost:8000/api/v1/vacancies/recent?limit=5
```

## 🔧 Настройка автоматического мониторинга

Отредактируйте `app/services/scheduler.py`:

```python
queries = [
    {"text": "python developer", "area": "1"},  # Москва
    {"text": "data analyst", "area": None},     # Вся Россия
]
```

Измените частоту проверки в `.env`:
```
CHECK_INTERVAL_MINUTES=30
```

## ⚠️ Решение проблем

**Ошибка подключения к БД:**
- Убедитесь, что PostgreSQL запущен
- Проверьте `DATABASE_URL` в `.env`

**Бот не отвечает:**
- Проверьте `TELEGRAM_BOT_TOKEN` в `.env`
- Убедитесь, что токен правильный

**"API limit reached" / Нет вакансий:**
- HeadHunter ограничивает ~100 запросов/день
- Проверьте квоту: `/quota` в боте
- Используйте `/recent` - не тратит квоту!
- Подробнее: [API_LIMITS.md](API_LIMITS.md)

**Redis не работает:**
- Rate limiting требует Redis!
- Запустите: `docker run -p 6379:6379 -d redis`

## 📝 Что дальше?

- Настройте свои поисковые запросы в планировщике
- Получайте автоматические уведомления о новых вакансиях
- Следите за трендами на рынке труда

Успехов в поиске работы! 🎯
