from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env", extra="ignore"
    )
    secret_key: str = Field(min_length=32)
    debug: bool = False
    allowed_hosts: str = "localhost,127.0.0.1"
    postgres_db: str
    postgres_user: str
    postgres_password: str
    postgres_host: str
    postgres_port: int
    broker_url: str = "amqp://guest:guest@localhost:5672//"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_tls: bool = False
    sender: str = "blog@example.org"
    ollama_url: str = "http://localhost:11434"
    embed_model: str = "all-minilm"
    chat_model: str = "qwen2.5:0.5b"
    secure_cookies: bool = False
    site_url: str = "http://localhost:8000"
