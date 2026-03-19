from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler

from app.core.logger import get_logger
from app.db.session import get_session
from app.keyboards import main_menu_keyboard
from app.handlers.helpers import ensure_user, safe_edit_or_reply
from app.services.user_service import UserService

logger = get_logger(__name__)

WELCOME_TEXT = (
    "👋 Olá, *{name}*! Bem-vindo ao *Finance Bot*.\n\n"
    "💡 Gerencie suas finanças pessoais diretamente pelo Telegram.\n\n"
    "Escolha uma opção abaixo:"
)


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    tg_user = update.effective_user
    async with get_session() as session:
        service = UserService(session)
        await service.get_or_create_user(
            telegram_id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
        )
    name = tg_user.first_name or tg_user.username or "usuário"
    await update.message.reply_text(
        WELCOME_TEXT.format(name=name),
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )
    logger.info(f"User started bot | telegram_id={tg_user.id}")


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    name = update.effective_user.first_name or "usuário"
    await update.callback_query.edit_message_text(
        WELCOME_TEXT.format(name=name),
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


async def noop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()


def register_start_handlers(app) -> None:
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CallbackQueryHandler(menu_callback, pattern="^menu$"))
    app.add_handler(CallbackQueryHandler(noop_callback, pattern="^noop$"))
