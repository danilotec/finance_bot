from pydantic_settings import BaseSettings
from pydantic import field_validator


class Settings(BaseSettings):
    BOT_TOKEN: str
    DATABASE_URL: str = "sqlite+aiosqlite:///./finance_bot.db"
    LOG_LEVEL: str = "INFO"

    @field_validator("BOT_TOKEN")
    @classmethod
    def token_must_not_be_empty(cls, v: str) -> str:
        if not v or v == "your_telegram_bot_token_here":
            raise ValueError("BOT_TOKEN must be set in .env file")
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
