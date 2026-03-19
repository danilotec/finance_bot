from telegram import Update
from telegram.ext import ContextTypes

from app.core.logger import get_logger

logger = get_logger(__name__)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error(
        f"Unhandled exception | update={update} | error={context.error}",
        exc_info=context.error,
    )
    if isinstance(update, Update) and update.effective_message:
        await update.effective_message.reply_text(
            "⚠️ Ocorreu um erro inesperado. Por favor, tente novamente.\n"
            "Se o problema persistir, use /start para reiniciar."
        )
