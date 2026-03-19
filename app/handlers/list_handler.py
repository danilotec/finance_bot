from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler

from app.core.logger import get_logger
from app.core.utils import format_currency, format_date
from app.db.session import get_session
from app.handlers.helpers import ensure_user
from app.keyboards import pagination_keyboard, back_keyboard
from app.models.transaction import TransactionType
from app.services.transaction_service import TransactionService

logger = get_logger(__name__)


def _format_transactions(transactions, page: int, total_pages: int, total: int) -> str:
    if not transactions:
        return "📭 Nenhuma transação encontrada."

    lines = [f"📋 *Transações* (página {page}/{total_pages} • {total} no total)\n"]
    for tx in transactions:
        emoji = "💰" if tx.type == TransactionType.INCOME else "💸"
        cat = tx.category_name or "—"
        desc = tx.description or "—"
        lines.append(
            f"{emoji} *{format_currency(tx.amount)}*\n"
            f"   📁 {cat} | 📝 {desc}\n"
            f"   🕐 {format_date(tx.created_at)}\n"
        )
    return "\n".join(lines)


async def _send_list(update: Update, user_id: int, page: int) -> None:
    async with get_session() as session:
        service = TransactionService(session)
        txs, total_pages, total = await service.list_transactions(user_id, page=page)

    text = _format_transactions(txs, page, total_pages, total)
    keyboard = pagination_keyboard(page, total_pages) if txs else back_keyboard()

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=keyboard
        )
    else:
        await update.message.reply_text(
            text, parse_mode="Markdown", reply_markup=keyboard
        )


async def list_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    async with get_session() as session:
        user_id = await ensure_user(update, session)
    await _send_list(update, user_id, page=1)


async def list_page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    _, page_str = update.callback_query.data.split(":")
    page = int(page_str)

    async with get_session() as session:
        user_id = await ensure_user(update, session)
    await _send_list(update, user_id, page)


def register_list_handlers(app) -> None:
    app.add_handler(CommandHandler("list", list_command_handler))
    app.add_handler(CallbackQueryHandler(list_page_callback, pattern=r"^list:\d+$"))
