from decimal import Decimal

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
from app.core.utils import parse_amount, format_currency
from app.db.session import get_session
from app.handlers.helpers import ensure_user
from app.handlers.states import AddTransactionStates
from app.keyboards import categories_keyboard, back_keyboard, main_menu_keyboard
from app.models.transaction import TransactionType
from app.services.category_service import CategoryService
from app.services.transaction_service import TransactionService

logger = get_logger(__name__)

WAITING_AMOUNT = AddTransactionStates.WAITING_AMOUNT
WAITING_CATEGORY = AddTransactionStates.WAITING_CATEGORY
WAITING_DESCRIPTION = AddTransactionStates.WAITING_DESCRIPTION


async def add_start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    _, tx_type = query.data.split(":")
    context.user_data["tx_type"] = tx_type
    emoji = "💰" if tx_type == "income" else "💸"
    label = "receita" if tx_type == "income" else "despesa"
    await query.edit_message_text(
        f"{emoji} *Adicionar {label}*\n\nDigite o *valor* (ex: 150,00):",
        parse_mode="Markdown",
        reply_markup=back_keyboard(),
    )
    return WAITING_AMOUNT


async def add_amount_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    amount = parse_amount(update.message.text)
    if amount is None:
        await update.message.reply_text(
            "⚠️ Valor inválido. Digite um número positivo (ex: *150,00* ou *1500*).",
            parse_mode="Markdown",
        )
        return WAITING_AMOUNT

    context.user_data["amount"] = amount
    tg_user = update.effective_user

    async with get_session() as session:
        user_id = await ensure_user(update, session)
        context.user_data["user_id"] = user_id
        service = CategoryService(session)
        categories = await service.list_categories(user_id)

    if not categories:
        context.user_data["category_id"] = None
        await update.message.reply_text(
            "📝 Sem categorias. Agora digite uma *descrição* (ou envie `-` para pular):",
            parse_mode="Markdown",
        )
        return WAITING_DESCRIPTION

    await update.message.reply_text(
        f"✅ Valor: *{format_currency(amount)}*\n\nEscolha uma *categoria*:",
        parse_mode="Markdown",
        reply_markup=categories_keyboard(categories, callback_prefix="pick_cat"),
    )
    return WAITING_CATEGORY


async def pick_category_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    _, cat_id = query.data.split(":")
    context.user_data["category_id"] = int(cat_id)
    await query.edit_message_text(
        "📝 Ótimo! Agora digite uma *descrição* (ou envie `-` para pular):",
        parse_mode="Markdown",
    )
    return WAITING_DESCRIPTION


async def add_description_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    description = None if text == "-" else text

    user_id: int = context.user_data["user_id"]
    amount: Decimal = context.user_data["amount"]
    category_id: int | None = context.user_data.get("category_id")
    tx_type_str: str = context.user_data["tx_type"]
    tx_type = TransactionType.INCOME if tx_type_str == "income" else TransactionType.EXPENSE

    async with get_session() as session:
        service = TransactionService(session)
        tx = await service.add_transaction(
            user_id=user_id,
            tx_type=tx_type,
            amount=amount,
            category_id=category_id,
            description=description,
        )

    emoji = "💰" if tx_type == TransactionType.INCOME else "💸"
    cat_label = tx.category_name or "Sem categoria"
    desc_label = tx.description or "-"

    await update.message.reply_text(
        f"{emoji} *Transação registrada!*\n\n"
        f"• Valor: *{format_currency(tx.amount)}*\n"
        f"• Categoria: {cat_label}\n"
        f"• Descrição: {desc_label}",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )
    context.user_data.clear()
    logger.info(f"Transaction added | user_id={user_id} | type={tx_type} | amount={amount}")
    return ConversationHandler.END


async def cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            "❌ Operação cancelada.",
            reply_markup=main_menu_keyboard(),
        )
    elif update.message:
        await update.message.reply_text("❌ Operação cancelada.", reply_markup=main_menu_keyboard())
    return ConversationHandler.END


def build_add_transaction_conversation() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(add_start_callback, pattern=r"^add:(income|expense)$"),
        ],
        states={
            WAITING_AMOUNT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_amount_handler),
            ],
            WAITING_CATEGORY: [
                CallbackQueryHandler(pick_category_callback, pattern=r"^pick_cat:\d+$"),
            ],
            WAITING_DESCRIPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_description_handler),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_handler, pattern="^cancel$"),
            CommandHandler("cancel", cancel_handler),
        ],
        per_message=False,
    )
