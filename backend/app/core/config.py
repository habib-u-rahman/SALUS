"""Application settings loaded from environment variables / .env using
Pydantic Settings: database connection, JWT auth, token lifetimes, CORS,
outbound email, external AI/data-source API keys, and the admin-tunable
sepsis alert threshold default.

Belongs to: shared infrastructure (app/core), used by every module.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed settings object populated from the environment / .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_ENV: str = "development"
    API_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "postgresql+psycopg://salus:salus@localhost:5432/salus"
    TEST_DATABASE_URL: str = "postgresql+psycopg://salus:salus@localhost:5432/salus_test"

    ADMIN_EMAIL: str = "admin@salus-hospital.pk"
    ADMIN_PASSWORD: str = ""
    DEMO_PASSWORD: str = ""

    JWT_SECRET: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_MINUTES: int = 15
    REFRESH_TOKEN_DAYS: int = 7
    EMAIL_CODE_MINUTES: int = 10

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    FRONTEND_URL: str = "http://localhost:5173"

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "no-reply@salus.local"

    GROQ_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    OPENFDA_API_KEY: str = ""
    UMLS_API_KEY: str = ""
    RXNAV_URL: str = "http://localhost:4000"

    SEPSIS_ALERT_THRESHOLD: float = 0.75
    # Minutes after an alert is resolved during which the same patient
    # cannot raise a new alert (alert grouping / rate limiting, Module 5/8).
    ALERT_REPEAT_MINUTES: int = 60
    # Hours of readings the risk model looks back over when scoring.
    SCORING_WINDOW_HOURS: int = 6

    # Background jobs (periodic rescoring sweep, health checks). Tests turn
    # this off so no thread outlives a test.
    SCHEDULER_ENABLED: bool = True
    # Default speed of the demo generator (Module 1): 240x plays an
    # 8 hour patient course in 2 minutes.
    GENERATOR_DEFAULT_SPEED: float = 240.0

    # Module 9 login/registration limits (Part E "keep the limits in
    # settings" rather than hard-coding them in routes).
    LOGIN_MAX_FAILED_ATTEMPTS: int = 5
    LOGIN_LOCKOUT_MINUTES: int = 15
    EMAIL_CODE_MAX_ATTEMPTS: int = 5
    RESEND_CODE_COOLDOWN_SECONDS: int = 60
    RESEND_CODE_MAX_PER_HOUR: int = 5
    FORGOT_PASSWORD_MAX_PER_HOUR: int = 3
    PASSWORD_RESET_TOKEN_MINUTES: int = 30
    REFRESH_TOKEN_REMEMBER_ME_DAYS: int = 30

    MODELS_DIR: str = "models_store"
    UPLOADS_DIR: str = "uploads"
    CHROMA_DIR: str = "chroma_db"

    # Module 3 (minimum slice for Module 7): which Recognizer
    # implementation get_recognizer() returns.
    RECOGNIZER: str = "demo"

    # Module 7 Patient Portal
    MEDICINE_SCAN_MAX_MB: int = 10
    FAMILY_INVITE_EXPIRE_DAYS: int = 7
    PORTAL_TIMEZONE: str = "Asia/Karachi"

    @property
    def cors_origins_list(self) -> list[str]:
        """CORS_ORIGINS as a list, split on commas (e.g. for multiple frontends)."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
