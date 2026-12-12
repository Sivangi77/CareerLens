from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PORT: int = 8000
    ENVIRONMENT: str = "development"

    MONGODB_URI: str
    JWT_SECRET: str
    GEMINI_API_KEY: str
    INTERNAL_SERVICE_SECRET: str

    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: str | None = None

    FRONTEND_URL: str = "http://localhost:5173"

    # Gemini model names
    GEMINI_CHAT_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_EMBED_MODEL: str = "models/gemini-embedding-001"
    EMBEDDING_DIM: int = 768

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()