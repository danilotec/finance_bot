from telegram import Update
from telegram.ext import (
    ContextTypes,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
)

from app.core.logger import get_logger
from app.db.session import get_session
from app.handlers.helpers import ensure_user
from app.handlers.states import AddCategoryStates
from app.keyboards import categories_manage_keyboard, back_keyboard, main_menu_keyboard
from app.services.category_service import CategoryService

logger = get_logger(__name__)

WAITING_NAME = AddCategoryStates.WAITING_NAME


async def categories_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "🗂 *Categorias*\n\nO que deseja fazer?",
        parse_mode="Markdown",
        reply_markup=categories_manage_keyboard(),
    )


async def categories_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        "🗂 *Categorias*\n\nO que deseja fazer?",
        parse_mode="Markdown",
        reply_markup=categories_manage_keyboard(),
    )


async def categories_list_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    async with get_session() as session:
        user_id = await ensure_user(update, session)
        service = CategoryService(session)
        categories = await service.list_categories(user_id)

    if not categories:
        text = "📭 Nenhuma categoria cadastrada."
    else:
        lines = ["📋 *Suas categorias:*\n"]
        for cat in categories:
            tag = " _(padrão)_" if cat.is_default else ""
            lines.append(f"  • {cat.name}{tag}")
        text = "\n".join(lines)

    await update.callback_query.edit_message_text(
        text, parse_mode="Markdown", reply_markup=back_keyboard()
    )


async def new_category_start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        "➕ *Nova Categoria*\n\nDigite o nome da categoria:",
        parse_mode="Markdown",
        reply_markup=back_keyboard(),
    )
    return WAITING_NAME


async def new_category_name_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = update.message.text.strip()

    async with get_session() as session:
        user_id = await ensure_user(update, session)
        service = CategoryService(session)
        result = await service.create_category(user_id, name)

    if result is None:
        await update.message.reply_text(
            f"⚠️ A categoria *{name}* já existe.",
            parse_mode="Markdown",
            reply_markup=back_keyboard(),
        )
    else:
        await update.message.reply_text(
            f"✅ Categoria *{result.name}* criada com sucesso!",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(),
        )

    return ConversationHandler.END


async def cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            "❌ Operação cancelada.", reply_markup=main_menu_keyboard()
        )
    else:
        await update.message.reply_text("❌ Cancelado.", reply_markup=main_menu_keyboard())
    return ConversationHandler.END


def build_categories_conversation() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(new_category_start_callback, pattern="^cat:new$"),
        ],
        states={
            WAITING_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, new_category_name_handler),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_handler, pattern="^cancel$"),
            CommandHandler("cancel", cancel_handler),
        ],
        per_message=False,
    )


def register_categories_handlers(app) -> None:
    app.add_handler(CommandHandler("categories", categories_command_handler))
    app.add_handler(CallbackQueryHandler(categories_menu_callback, pattern="^categories$"))
    app.add_handler(CallbackQueryHandler(categories_list_callback, pattern="^cat:list$"))
    app.add_handler(build_categories_conversation())
