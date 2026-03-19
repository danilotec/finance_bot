from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from app.schemas.schemas import CategoryOut


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("➕ Receita", callback_data="add:income"),
            InlineKeyboardButton("➖ Despesa", callback_data="add:expense"),
        ],
        [
            InlineKeyboardButton("📋 Transações", callback_data="list:1"),
            InlineKeyboardButton("📊 Resumo", callback_data="summary"),
        ],
        [
            InlineKeyboardButton("🗂 Categorias", callback_data="categories"),
            InlineKeyboardButton("📤 Exportar CSV", callback_data="export"),
        ],
    ])


def categories_keyboard(
    categories: list[CategoryOut],
    callback_prefix: str,
    include_back: bool = True,
) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(cat.name, callback_data=f"{callback_prefix}:{cat.id}")]
        for cat in categories
    ]
    if include_back:
        buttons.append([InlineKeyboardButton("🔙 Voltar", callback_data="menu")])
    return InlineKeyboardMarkup(buttons)


def pagination_keyboard(
    current_page: int,
    total_pages: int,
    callback_prefix: str = "list",
) -> InlineKeyboardMarkup:
    buttons = []
    nav = []
    if current_page > 1:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"{callback_prefix}:{current_page - 1}"))
    nav.append(InlineKeyboardButton(f"{current_page}/{total_pages}", callback_data="noop"))
    if current_page < total_pages:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"{callback_prefix}:{current_page + 1}"))
    buttons.append(nav)
    buttons.append([InlineKeyboardButton("🏠 Menu", callback_data="menu")])
    return InlineKeyboardMarkup(buttons)


def confirm_keyboard(confirm_data: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Confirmar", callback_data=confirm_data),
            InlineKeyboardButton("❌ Cancelar", callback_data="cancel"),
        ]
    ])


def back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Menu", callback_data="menu")]
    ])


def summary_period_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📅 Mês atual", callback_data="summary:current"),
            InlineKeyboardButton("📅 Mês anterior", callback_data="summary:last"),
        ],
        [InlineKeyboardButton("🔙 Menu", callback_data="menu")],
    ])


def categories_manage_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Nova Categoria", callback_data="cat:new")],
        [InlineKeyboardButton("📋 Listar", callback_data="cat:list")],
        [InlineKeyboardButton("🔙 Menu", callback_data="menu")],
    ])
