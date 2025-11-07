# 🚀 Деплой на VPS

## Предварительные требования

На VPS должно быть установлено:
- Docker (>= 20.10)
- Docker Compose (>= 2.0)
- Git

## 📦 Установка Docker на Ubuntu/Debian

```bash
# Обновить систему
sudo apt update && sudo apt upgrade -y

# Установить Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Добавить пользователя в группу docker
sudo usermod -aG docker $USER

# Установить Docker Compose
sudo apt install docker-compose-plugin -y

# Перезайти в систему
exit
```

## 🔧 Деплой бота

### 1. Клонировать репозиторий

```bash
# Создать директорию для проекта
mkdir -p ~/apps
cd ~/apps

# Клонировать проект (замените на ваш репозиторий)
git clone https://github.com/your-username/vacancies.git
cd vacancies
```

### 2. Настроить окружение

```bash
# Создать .env файл
cp .env.example .env

# Отредактировать .env
nano .env
```

**Важно!** Измените в `.env`:

```env
# Database (внутри Docker используйте имена сервисов)
DATABASE_URL=postgresql://vacancies_user:vacancies_pass@postgres:5432/vacancies_db

# Redis (внутри Docker)
REDIS_URL=redis://redis:6379/0

# Telegram Bot
TELEGRAM_BOT_TOKEN=ваш_токен_от_BotFather

# Прокси (если нужен на VPS)
# TELEGRAM_PROXY_URL=http://127.0.0.1:10808
# Или отключите, если на VPS нет блокировок:
# TELEGRAM_PROXY_URL=
```

### 3. Запустить контейнеры

```bash
# Собрать и запустить все сервисы
docker compose up -d --build

# Проверить статус
docker compose ps

# Посмотреть логи бота
docker compose logs -f bot

# Посмотреть логи всех сервисов
docker compose logs -f
```

### 4. Применить миграции БД

```bash
# Зайти в контейнер бота
docker compose exec bot bash

# Применить миграции Alembic
uv run alembic upgrade head

# Выйти из контейнера
exit
```

## 🔄 Обновление бота

```bash
# Перейти в директорию проекта
cd ~/apps/vacancies

# Получить изменения
git pull

# Пересобрать и перезапустить
docker compose up -d --build

# Применить миграции (если есть новые)
docker compose exec bot uv run alembic upgrade head
```

## 📊 Управление

```bash
# Остановить бота
docker compose stop bot

# Запустить бота
docker compose start bot

# Перезапустить все сервисы
docker compose restart

# Полная остановка
docker compose down

# Остановка с удалением volumes (ОПАСНО - удалит БД!)
docker compose down -v

# Посмотреть использование ресурсов
docker stats
```

## 🔍 Логи и отладка

```bash
# Логи бота в реальном времени
docker compose logs -f bot

# Последние 100 строк логов
docker compose logs --tail=100 bot

# Логи PostgreSQL
docker compose logs -f postgres

# Логи Redis
docker compose logs -f redis

# Проверить состояние контейнеров
docker compose ps

# Зайти в контейнер для отладки
docker compose exec bot bash
```

## 🛡️ Безопасность

### Настройка firewall

```bash
# Установить UFW (если не установлен)
sudo apt install ufw

# Разрешить SSH
sudo ufw allow 22/tcp

# Разрешить HTTP/HTTPS (если планируете веб-интерфейс)
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Включить firewall
sudo ufw enable

# Проверить статус
sudo ufw status
```

### Настройка автозапуска

Docker Compose автоматически перезапустит контейнеры при перезагрузке сервера благодаря `restart: unless-stopped`.

Проверить автозапуск Docker:

```bash
sudo systemctl enable docker
sudo systemctl status docker
```

## 📈 Мониторинг

### Проверка работоспособности

```bash
# Проверить, что бот работает
docker compose exec bot ps aux | grep bot.py

# Проверить подключение к БД
docker compose exec postgres psql -U vacancies_user -d vacancies_db -c "SELECT version();"

# Проверить Redis
docker compose exec redis redis-cli ping
```

### Telegram Health Check

Отправьте `/start` в вашего бота - он должен ответить.

## 🔐 Бэкапы БД

```bash
# Создать бэкап
docker compose exec postgres pg_dump -U vacancies_user vacancies_db > backup_$(date +%Y%m%d_%H%M%S).sql

# Восстановить из бэкапа
docker compose exec -T postgres psql -U vacancies_user vacancies_db < backup_20250107_120000.sql
```

## 🌐 Настройка прокси на VPS (если нужно)

Если на вашем VPS тоже заблокирован Telegram:

```bash
# Установить и настроить прокси (например, Shadowsocks)
# Затем раскомментировать в .env:
TELEGRAM_PROXY_URL=http://127.0.0.1:10808

# Или использовать network_mode: host в docker-compose.yml
```

## ❓ Troubleshooting

### Бот не отвечает

```bash
# Проверить логи
docker compose logs --tail=50 bot

# Проверить переменные окружения
docker compose exec bot env | grep TELEGRAM

# Перезапустить бота
docker compose restart bot
```

### Ошибки подключения к БД

```bash
# Проверить, что PostgreSQL запущен
docker compose ps postgres

# Проверить логи PostgreSQL
docker compose logs postgres

# Проверить подключение
docker compose exec postgres psql -U vacancies_user -d vacancies_db -c "\conninfo"
```

### Недостаточно памяти

```bash
# Посмотреть использование ресурсов
docker stats

# Освободить неиспользуемые образы
docker system prune -a

# Ограничить память для контейнеров в docker-compose.yml:
# deploy:
#   resources:
#     limits:
#       memory: 512M
```

## 📞 Дополнительная помощь

- Логи: `docker compose logs -f`
- Статус: `docker compose ps`
- Документация Docker: https://docs.docker.com/
- Документация aiogram: https://docs.aiogram.dev/
