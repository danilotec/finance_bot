from functools import wraps
from typing import Callable

from telegram import Update
from telegram.ext import ContextTypes

from app.core.logger import get_logger
from app.db.session import get_session
from app.services.user_service import UserService

logger = get_logger(__name__)


def with_session(func: Callable) -> Callable:
    """Decorator that injects an async session into the handler."""
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, **kwargs):
        async with get_session() as session:
            return await func(update, context, session=session, **kwargs)
    return wrapper


async def ensure_user(update: Update, session) -> int:
    """Get or create the user and return internal user_id."""
    tg_user = update.effective_user
    service = UserService(session)
    user = await service.get_or_create_user(
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
    )
    return user.id


async def safe_edit_or_reply(update: Update, text: str, **kwargs) -> None:
    """Edit existing message if from callback, else send new."""
    if update.callback_query:
        await update.callback_query.edit_message_text(text, **kwargs)
    elif update.message:
        await update.message.reply_text(text, **kwargs)
