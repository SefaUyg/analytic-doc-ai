from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    app_name: str = "AnalyticDoc AI"
    app_version: str = "1.0.0"
    debug: bool = False
    allowed_origins: list[str] = ["http://localhost:3000"]

    # Google Gemini (Generative Language API)
    gemini_api_key: str
    gemini_model: str = "gemini-2.0-flash"
    gemini_router_model: str = "gemini-2.0-flash"

    # Vector Store (embeddings stay local via sentence-transformers)
    faiss_index_path: str = "data/faiss_index"
    chunk_size: int = 1024
    chunk_overlap: int = 128
    top_k_results: int = 6

    # Uploads
    upload_dir: str = "data/uploads"
    max_file_size_mb: int = 50
    allowed_extensions: list[str] = ["pdf", "csv", "xlsx", "xls", "docx", "txt"]

    # Rate limiting
    rate_limit_requests: int = 30
    rate_limit_period: str = "minute"

    # PII filtering
    pii_filter_enabled: bool = True
    pii_entities: list[str] = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE"]

    # Code sandbox
    sandbox_timeout_seconds: int = 30
    sandbox_max_memory_mb: int = 256


@lru_cache
def get_settings() -> Settings:
    return Settings()
