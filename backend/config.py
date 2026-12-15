"""Application settings loaded safely from environment variables and .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    SQLITE_DB_PATH: str = "./backend/tmp/bharatcredit.db"
    LYZR_API_KEY: str = ""
    LYZR_SUPERFLOW_CANCEL_URL: str = ""
    LYZR_COGNIS_API_URL: str = ""
    LYZR_SUPERFLOW_WEBHOOK_URL: str = ""
    LYZR_APPROVAL_BASE_URL: str = "https://inference.studio.lyzr.ai"
    LYZR_WORKFLOW_ID: str = ""
    LYZR_WEBHOOK_SECRET: str = ""
    BHARATCREDIT_CORE_URL: str = ""
    BHARATCREDIT_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    GEMINI_VISION_MODEL: str = "gemini-2.5-flash"
    BHASHINI_USER_ID: str = ""
    BHASHINI_API_KEY: str = ""
    BHASHINI_ULCA_URL: str = ""


def get_settings() -> Settings:
    return Settings()
