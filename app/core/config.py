from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'leadgen-agent'
    env: str = 'dev'
    log_level: str = 'INFO'

    database_url: str

    google_places_api_key: str = ''
    google_places_max_pages: int = 3
    google_places_page_delay_seconds: int = 2

    crawl_timeout_seconds: int = 12
    crawl_concurrency: int = 8

    smtp_host: str = ''
    smtp_port: int = 587
    smtp_username: str = ''
    smtp_password: str = ''
    from_email: str = 'sales@example.com'

    openai_api_key: str = ''
    openai_model: str = 'gpt-4.1-mini'

    tracking_base_url: str = 'http://localhost:8000'
    follow_up_delay_days: int = 3
    max_follow_ups: int = 2

    slack_webhook_url: str = ''
    handoff_email: str = ''


@lru_cache
def get_settings() -> Settings:
    return Settings()
