from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "TripGenie"
    app_version: str = "0.1.0"
    app_env: str = "development"
    log_level: str = "INFO"
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8000, ge=1, le=65535)
    cors_allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    database_url: str = "postgresql+psycopg://tripgenie:replace-me@localhost:5432/tripgenie"
    jwt_access_secret: str = ""
    jwt_refresh_secret: str = ""
    jwt_access_ttl_seconds: int = Field(default=900, ge=60)
    jwt_refresh_ttl_seconds: int = Field(default=1209600, ge=300)
    llm_provider: str = "mock"
    llm_api_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = "gemini-2.0-flash"
    llm_timeout_seconds: float = Field(default=30, ge=1, le=300)
    external_provider_mode: str = "mock"
    maps_api_base_url: str = "https://nominatim.openstreetmap.org"
    maps_api_key: str = ""
    weather_api_base_url: str = "https://api.open-meteo.com"
    weather_api_key: str = ""
    accommodation_api_base_url: str = ""
    accommodation_api_key: str = ""
    external_timeout_seconds: float = Field(default=10, ge=1, le=120)
    external_max_retries: int = Field(default=2, ge=0, le=5)
    rag_enabled: bool = True
    rag_persist_directory: str = "./.tripgenie_chroma"
    rag_collection_name: str = "tripgenie_travel_guides"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_allowed_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
