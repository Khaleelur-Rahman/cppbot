"""Centralised configuration loaded from environment / .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load .env from project root (one level above app/).
# override=False means real environment variables always win over .env values,
# so Docker / systemd env vars take precedence automatically.
_env_file = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=_env_file, override=False)


@dataclass(frozen=True)
class Config:
    telegram_token: str
    timezone: str
    daily_send_hour: int
    daily_send_minute: int
    ollama_base_url: str
    ollama_model: str
    ollama_timeout: int          # seconds; generation on CPU can be slow
    db_path: str
    dry_run: bool
    log_level: str
    log_dir: str
    admin_chat_id: Optional[int]  # if set, the bot DMs this ID on critical errors


def load_config() -> Config:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is not set. "
            "Copy .env.example to .env and fill in your token."
        )

    raw_admin = os.environ.get("ADMIN_CHAT_ID", "")
    admin_chat_id: Optional[int] = int(raw_admin) if raw_admin.strip() else None

    db_path = os.environ.get("DB_PATH", "./data/bot.db")
    # LOG_DIR defaults to the same directory as the database file
    log_dir = os.environ.get("LOG_DIR", str(Path(db_path).parent))

    return Config(
        telegram_token=token,
        timezone=os.environ.get("TIMEZONE", "Asia/Singapore"),
        daily_send_hour=int(os.environ.get("DAILY_SEND_HOUR", "8")),
        daily_send_minute=int(os.environ.get("DAILY_SEND_MINUTE", "0")),
        ollama_base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_model=os.environ.get("OLLAMA_MODEL", "llama3.1:8b"),
        ollama_timeout=int(os.environ.get("OLLAMA_TIMEOUT", "300")),
        db_path=db_path,
        dry_run=os.environ.get("DRY_RUN", "false").lower() in ("1", "true", "yes"),
        log_level=os.environ.get("LOG_LEVEL", "INFO"),
        log_dir=log_dir,
        admin_chat_id=admin_chat_id,
    )
