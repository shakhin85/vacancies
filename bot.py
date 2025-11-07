import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from app.core.config import settings
from app.bot.handlers import router
from aiohttp import ClientTimeout

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def main():
    """Main bot function"""
    # Configure session with proxy if needed
    session = None

    if settings.telegram_use_local_server:
        # Use local Bot API server
        logger.info(f"Using local Bot API server: {settings.telegram_local_server_url}")
        session = AiohttpSession(
            api=TelegramAPIServer.from_base(settings.telegram_local_server_url),
            timeout=30
        )
    elif settings.telegram_proxy_url:
        # Use proxy
        logger.info(f"Using proxy: {settings.telegram_proxy_url}")
        session = AiohttpSession(
            proxy=settings.telegram_proxy_url,
            timeout=30
        )
    else:
        # Default session with increased timeout
        logger.info("Using direct connection with default timeout")
        session = AiohttpSession(
            timeout=30
        )

    # Initialize bot and dispatcher
    bot = Bot(token=settings.telegram_bot_token, session=session)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Register handlers
    dp.include_router(router)

    logger.info("Starting bot...")

    try:
        # Start polling
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
