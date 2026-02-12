from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_env: str = 'development'
    app_host: str = '0.0.0.0'
    app_port: int = 8000

    postgres_url: str = 'postgresql+psycopg://postgres:postgres@localhost:5432/editor'
    redis_url: str = 'redis://localhost:6379/0'

    s3_endpoint_url: str = 'http://localhost:9000'
    s3_region: str = 'us-east-1'
    s3_access_key: str = 'minioadmin'
    s3_secret_key: str = 'minioadmin'
    s3_bucket: str = 'video-editor'

    upload_chunk_size_bytes: int = 5 * 1024 * 1024
    upload_max_bytes: int = 2 * 1024 * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
