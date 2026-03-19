import asyncio

from telegram.ext import Application

from app.core.config import settings
from app.core.logger import get_logger
from app.db.session import init_db
from app.handlers import (
    register_start_handlers,
    build_add_transaction_conversation,
    register_list_handlers,
    register_summary_handlers,
    register_categories_handlers,
    register_export_handlers,
    error_handler,
)

logger = get_logger(__name__)


def build_app() -> Application:
    app = Application.builder().token(settings.BOT_TOKEN).build()

    # Register all handlers
    register_start_handlers(app)
    app.add_handler(build_add_transaction_conversation())
    register_list_handlers(app)
    register_summary_handlers(app)
    register_categories_handlers(app)
    register_export_handlers(app)

    # Global error handler
    app.add_error_handler(error_handler)

    return app


async def main() -> None:
    logger.info("Initializing database...")
    await init_db()

    logger.info("Starting Finance Bot...")
    app = build_app()

    await app.initialize()
    await app.start()
    logger.info("Bot is running. Press Ctrl+C to stop.")
    await app.updater.start_polling(allowed_updates=["message", "callback_query"])

    # Keep running until interrupted
    stop_event = asyncio.Event()
    try:
        await stop_event.wait()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Shutting down...")
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()
        logger.info("Bot stopped.")


if __name__ == "__main__":
    asyncio.run(main())
