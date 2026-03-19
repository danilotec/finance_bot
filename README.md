# 💰 Finance Bot

Bot de controle financeiro pessoal para Telegram, construído com Python 3.11+, python-telegram-bot, SQLAlchemy assíncrono e Alembic.

---

## 🏗 Arquitetura

```
finance_bot/
│
├── app/
│   ├── core/               # Config, logger, utils
│   │   ├── config.py       # Pydantic Settings (.env)
│   │   ├── logger.py       # Structured logging
│   │   └── utils.py        # Helpers (parse_amount, format_currency…)
│   │
│   ├── db/
│   │   └── session.py      # Engine, AsyncSession, get_session()
│   │
│   ├── models/             # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── category.py
│   │   └── transaction.py
│   │
│   ├── schemas/            # Pydantic DTOs
│   │   └── schemas.py
│   │
│   ├── repositories/       # Data access layer
│   │   ├── user_repository.py
│   │   ├── category_repository.py
│   │   └── transaction_repository.py
│   │
│   ├── services/           # Business logic layer
│   │   ├── user_service.py
│   │   ├── category_service.py
│   │   └── transaction_service.py
│   │
│   ├── handlers/           # Telegram handlers (FSM + callbacks)
│   │   ├── start_handler.py
│   │   ├── add_handler.py      # ConversationHandler (FSM)
│   │   ├── list_handler.py
│   │   ├── summary_handler.py
│   │   ├── categories_handler.py
│   │   ├── export_handler.py
│   │   ├── error_handler.py
│   │   ├── helpers.py          # DI helpers
│   │   └── states.py           # FSM states (IntEnum)
│   │
│   ├── keyboards/          # InlineKeyboard builders
│   │   └── keyboards.py
│   │
│   └── main.py             # Entry point
│
├── alembic/                # Database migrations
│   ├── env.py
│   └── versions/
│       └── 0001_initial_schema.py
│
├── tests/                  # Unit tests (pytest-asyncio)
│   ├── conftest.py
│   ├── test_services.py
│   ├── test_transactions.py
│   └── test_utils.py
│
├── .env.example
├── alembic.ini
├── Dockerfile
├── pytest.ini
└── requirements.txt
```

### Fluxo de camadas

```
Telegram Update
     │
     ▼
  Handler        ← valida input, chama serviço, formata resposta
     │
     ▼
  Service        ← regras de negócio, orquestra repositórios
     │
     ▼
  Repository     ← SQL via SQLAlchemy (somente acesso a dados)
     │
     ▼
  Database (SQLite / PostgreSQL)
```

---

## ⚙️ Configuração

### 1. Clone e crie o ambiente virtual

```bash
git clone <repo>
cd finance_bot
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure o `.env`

```bash
cp .env.example .env
```

Edite o arquivo `.env`:

```env
BOT_TOKEN=123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
DATABASE_URL=sqlite+aiosqlite:///./finance_bot.db
LOG_LEVEL=INFO
```

> Para obter um token: fale com [@BotFather](https://t.me/BotFather) no Telegram → `/newbot`.

---

## 🗄 Migrations com Alembic

```bash
# Aplicar todas as migrations
alembic upgrade head

# Criar nova migration (após alterar models)
alembic revision --autogenerate -m "describe change"

# Reverter última migration
alembic downgrade -1

# Ver histórico
alembic history
```

---

## 🚀 Rodando o Bot

```bash
python -m app.main
```

Ou com Docker:

```bash
docker build -t finance-bot .
docker run --env-file .env finance-bot
```

---

## 🧪 Rodando os Testes

```bash
pytest -v
```

Os testes usam SQLite em memória — nenhuma configuração extra necessária.

---

## 🤖 Comandos do Bot

| Comando | Descrição |
|---------|-----------|
| `/start` | Inicia o bot e exibe o menu principal |
| `/add` | Inicia fluxo de adição de transação |
| `/list` | Lista transações com paginação |
| `/summary` | Exibe resumo mensal |
| `/categories` | Gerencia categorias |
| `/cancel` | Cancela operação em andamento |

### Menu interativo

O bot funciona principalmente via **botões inline**. O fluxo de adição de transação usa FSM (máquina de estados finitos):

```
[Botão: ➕ Receita]
    → Digite o valor: 150,00
    → Escolha a categoria: [Alimentação] [Transporte] …
    → Digite a descrição: Almoço executivo
    → ✅ Transação registrada!
```

---

## 📊 Banco de Dados

### Tabelas

**users**
| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | INTEGER PK | ID interno |
| telegram_id | BIGINT UNIQUE | ID do usuário no Telegram |
| username | VARCHAR(64) | Username do Telegram |
| first_name | VARCHAR(128) | Primeiro nome |

**categories**
| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | INTEGER PK | ID interno |
| user_id | INTEGER FK | Referência ao usuário |
| name | VARCHAR(64) | Nome da categoria |
| is_default | BOOLEAN | Se é categoria padrão |

**transactions**
| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | INTEGER PK | ID interno |
| user_id | INTEGER FK | Referência ao usuário |
| category_id | INTEGER FK | Referência à categoria |
| type | ENUM | `income` ou `expense` |
| amount | NUMERIC(12,2) | Valor da transação |
| description | VARCHAR(255) | Descrição opcional |
| created_at | DATETIME | Data/hora da transação |

---

## 📈 Escalabilidade

Para migrar para PostgreSQL, basta alterar o `.env`:

```env
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/finance_bot
```

E adicionar ao `requirements.txt`:
```
asyncpg
```

A aplicação não possui nenhum código SQLite-específico (exceto a função de datas no `monthly_summary` — substituir `strftime` por `EXTRACT` para PostgreSQL).

---

## 🔐 Segurança

- Token do bot isolado em variável de ambiente, nunca hardcoded
- Toda entrada de usuário é validada antes de chegar ao repositório
- ORM SQLAlchemy previne SQL injection por design
- Cada usuário acessa apenas seus próprios dados (isolamento por `user_id`)

---

## 🗂 Categorias Padrão

Ao criar conta, o usuário recebe automaticamente:

`Alimentação` · `Transporte` · `Moradia` · `Saúde` · `Lazer` · `Educação` · `Vestuário` · `Salário` · `Freelance` · `Investimentos` · `Outros`
