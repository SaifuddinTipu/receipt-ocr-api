from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/receipt_ocr"
    sync_database_url: str = "postgresql://postgres:postgres@localhost:5432/receipt_ocr"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "change-this-secret-key-at-least-32-chars"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    anthropic_api_key: str = "sk-ant-placeholder"
    max_file_size_mb: int = 10
    allowed_extensions: str = "jpg,jpeg,png,pdf"

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.allowed_extensions.split(",")]


settings = Settings()
