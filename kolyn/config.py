"""Configuration management for KOLyn."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env file from project root
_env_path = Path(__file__).parent.parent / ".env"
load_dotenv(_env_path)


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self):
        self.anthropic_api_key: str = self._require("ANTHROPIC_API_KEY")
        self.slack_bot_token: str = self._require("SLACK_BOT_TOKEN")
        self.slack_app_token: str = self._require("SLACK_APP_TOKEN")
        self.database_path: str = os.getenv("DATABASE_PATH", "./kolyn.db")

    @staticmethod
    def _require(key: str) -> str:
        value = os.getenv(key)
        if not value:
            raise ValueError(
                f"Missing required environment variable: {key}\n"
                f"Please set it in your .env file. See .env.example for reference."
            )
        return value


settings = Settings()
