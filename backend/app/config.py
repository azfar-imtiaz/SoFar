from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )

    # App
    environment: str = "local"
    secret_key: str = "change_me_in_production"

    # Postgres
    database_url: str

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # Qdrant
    qdrant_url: str = "http://qdrant:6333"
    qdrant_api_key: str = ""

    # LLM
    google_api_key: str

    # Embeddings
    openai_api_key: str

    # Google Books
    google_books_api_key: str


settings = Settings()