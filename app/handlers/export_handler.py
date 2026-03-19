import io
from datetime import datetime, timezone

from telegram import Update
from telegram.ext import ContextTypes, CallbackQueryHandler

from app.core.logger import get_logger
from app.db.session import get_session
from app.handlers.helpers import ensure_user
from app.services.transaction_service import TransactionService

logger = get_logger(__name__)


async def export_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer("⏳ Gerando CSV...")
    await update.callback_query.edit_message_text("⏳ Gerando seu arquivo de exportação...")

    async with get_session() as session:
        user_id = await ensure_user(update, session)
        service = TransactionService(session)
        csv_content = await service.export_csv(user_id)

    if not csv_content.strip():
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="📭 Nenhuma transação encontrada para exportar.",
        )
        return

    filename = f"financas_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
    file_obj = io.BytesIO(csv_content.encode("utf-8-sig"))
    file_obj.name = filename

    await context.bot.send_document(
        chat_id=update.effective_chat.id,
        document=file_obj,
        filename=filename,
        caption="📤 Suas transações exportadas com sucesso!",
    )
    logger.info(f"CSV exported | user_id={user_id}")


def register_export_handlers(app) -> None:
    app.add_handler(CallbackQueryHandler(export_callback, pattern="^export$"))
