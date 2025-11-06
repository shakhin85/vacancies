"""
Script to run all application components simultaneously
"""
import asyncio
import logging
from multiprocessing import Process
import uvicorn
from app.core.config import settings
from app.db.database import init_db
from app.services.scheduler import VacancyMonitor

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def run_api():
    """Run FastAPI application"""
    logger.info("Starting FastAPI backend...")
    init_db()
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=False
    )


def run_bot():
    """Run Telegram bot"""
    logger.info("Starting Telegram bot...")
    import bot
    asyncio.run(bot.main())


def run_scheduler():
    """Run vacancy monitoring scheduler"""
    logger.info("Starting vacancy monitor...")

    # Define search queries for monitoring
    queries = [
        {"text": "python developer", "area": "1"},  # Moscow
        {"text": "data analyst", "area": None},     # All regions
    ]

    monitor = VacancyMonitor(search_queries=queries)
    monitor.start()

    # Keep running
    try:
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down monitor...")
        monitor.stop()


def main():
    """Main function to run all components"""
    logger.info("=" * 60)
    logger.info("Starting HH Vacancies Monitor")
    logger.info("=" * 60)

    # Create processes for each component
    processes = []

    # Start API
    api_process = Process(target=run_api, name="API")
    api_process.start()
    processes.append(api_process)

    # Start Bot
    bot_process = Process(target=run_bot, name="Bot")
    bot_process.start()
    processes.append(bot_process)

    # Start Scheduler
    scheduler_process = Process(target=run_scheduler, name="Scheduler")
    scheduler_process.start()
    processes.append(scheduler_process)

    logger.info("\n" + "=" * 60)
    logger.info("All components started successfully!")
    logger.info("=" * 60)
    logger.info("\nRunning services:")
    logger.info(f"  • FastAPI:   http://{settings.app_host}:{settings.app_port}")
    logger.info(f"  • API Docs:  http://{settings.app_host}:{settings.app_port}/docs")
    logger.info(f"  • Telegram Bot: Active")
    logger.info(f"  • Scheduler: Checking every {settings.check_interval_minutes} minutes")
    logger.info("\nPress Ctrl+C to stop all services")
    logger.info("=" * 60 + "\n")

    try:
        # Wait for all processes
        for process in processes:
            process.join()
    except KeyboardInterrupt:
        logger.info("\n\nShutting down all services...")
        for process in processes:
            process.terminate()
            process.join()
        logger.info("All services stopped. Goodbye!")


if __name__ == "__main__":
    main()
