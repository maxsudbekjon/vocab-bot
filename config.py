import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Settings:
    bot_token: str
    database_url: str

def load_settings() -> Settings:
    return Settings(
        bot_token=os.getenv("BOT_TOKEN", "PUT_YOUR_TOKEN_HERE"),
        database_url=os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./vocab.db"),
    )

settings = load_settings()
