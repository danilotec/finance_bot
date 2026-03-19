from datetime import datetime, timezone

from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler

from app.core.logger import get_logger
from app.core.utils import format_currency
from app.db.session import get_session
from app.handlers.helpers import ensure_user
from app.keyboards import summary_period_keyboard, back_keyboard
from app.models.transaction import TransactionType
from app.services.transaction_service import TransactionService

logger = get_logger(__name__)

MONTHS_PT = [
    "", "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]


def _build_summary_text(summary, label: str) -> str:
    balance_emoji = "🟢" if summary.balance >= 0 else "🔴"
    lines = [
        f"📊 *Resumo — {label}*\n",
        f"💰 Receitas:  *{format_currency(summary.total_income)}*",
        f"💸 Despesas: *{format_currency(summary.total_expense)}*",
        f"{balance_emoji} Saldo:      *{format_currency(summary.balance)}*",
    ]
    if hasattr(summary, "by_category") and summary.by_category:
        lines.append("\n📁 *Por categoria:*")
        for cat in sorted(summary.by_category, key=lambda x: x.total, reverse=True):
            lines.append(f"  • {cat.category_name}: {format_currency(cat.total)} ({cat.count}x)")
    return "\n".join(lines)


async def summary_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "📊 *Resumo financeiro*\n\nEscolha o período:",
        parse_mode="Markdown",
        reply_markup=summary_period_keyboard(),
    )


async def summary_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    _, period = update.callback_query.data.split(":")

    now = datetime.now(timezone.utc)

    if period == "current":
        year, month = now.year, now.month
    else:
        month = now.month - 1 or 12
        year = now.year if now.month > 1 else now.year - 1

    async with get_session() as session:
        user_id = await ensure_user(update, session)
        service = TransactionService(session)
        summary = await service.monthly_summary(user_id, year, month)

    label = f"{MONTHS_PT[month]} {year}"
    text = _build_summary_text(summary, label)
    await update.callback_query.edit_message_text(
        text, parse_mode="Markdown", reply_markup=back_keyboard()
    )


async def summary_select_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        "📊 *Resumo financeiro*\n\nEscolha o período:",
        parse_mode="Markdown",
        reply_markup=summary_period_keyboard(),
    )


def register_summary_handlers(app) -> None:
    app.add_handler(CommandHandler("summary", summary_command_handler))
    app.add_handler(CallbackQueryHandler(summary_select_callback, pattern="^summary$"))
    app.add_handler(CallbackQueryHandler(summary_callback, pattern=r"^summary:(current|last)$"))
