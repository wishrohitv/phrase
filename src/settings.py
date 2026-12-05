from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Phrase"

    ORIGINS: list[str] = ["*"]
    DATABASE_URL: str
    REDIS_URL: str
    SECRET_KEY: SecretStr
    SALT_ROUNDS: int = 14

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hour
    ACCESS_TOKEN_SECRET_KEY: SecretStr
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 15  # 15 days
    REFRESH_TOKEN_SECRET_KEY: SecretStr

    GEMINI_API_KEY: SecretStr

    # Open router api key
    OPENROUTER_API_KEY: SecretStr

    # Opensubtitle
    OPENSUBTITLE_KEY: SecretStr
    OPENSUBTITLE_USERNAME: str
    OPENSUBTITLE_PASSWORD: SecretStr

    # SubDL key
    SUBDL_KEY: SecretStr
    # Brevo api key for email
    BREVO_API_KEY: SecretStr
    BREVO_SMTP_KEY: SecretStr

    # DODO payments for subscriptions
    DODO_PAYMENTS_API_KEY: SecretStr
    DODO_PAYMENTS_WEBHOOK_KEY: SecretStr
    DODO_PAYMENTS_MODE: str
    OPENROUTER_MODELS: list[str] = [
        "baidu/ernie-5.5-flash-preview:free",
        "recursive/flint-v1.0:free",
        # "cohere/north-mini-code:free",
        "nvidia/nemotron-3.5-super-vl:free",
        # "openrouter/free",
    ]

    ADMIN_EMAIL: SecretStr
    AMDIN_PASSWORD: SecretStr
    ADMIN_NAME: str
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # Skips over variables not defined in this class
    )


settings = Settings()
