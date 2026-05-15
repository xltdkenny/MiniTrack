from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "minitrack-service"
    database_url: str = "sqlite:///./minitrack.db"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    refresh_token_days: int = 30
    internal_api_key: str = "dev-internal-key"
    user_service_url: str = "http://user-service:8000"
    notification_service_url: str = "http://notification-service:8000"
    broker_url: str = "amqp://guest:guest@rabbitmq:5672/%2F"


@lru_cache
def get_settings() -> Settings:
    return Settings()
