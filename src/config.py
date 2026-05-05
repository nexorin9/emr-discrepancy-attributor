"""Configuration management for EMR Discrepancy Attributor."""
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings


# Load .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = Field(
        default="sqlite:///./emr_discrepancy.db",
        description="SQLAlchemy database URL"
    )

    # LLM Configuration
    llm_provider: str = Field(
        default="ollama",
        description="LLM provider: 'ollama' or 'openai'"
    )
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama API base URL"
    )
    ollama_model: str = Field(
        default="qwen2.5",
        description="Ollama model name"
    )
    openai_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API key"
    )
    openai_model: str = Field(
        default="gpt-4",
        description="OpenAI model name"
    )
    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        description="OpenAI base URL"
    )

    # Application
    app_name: str = "EMR Discrepancy Attributor"
    debug: bool = Field(default=False, description="Debug mode")

    # Paths
    data_dir: Path = Field(default=Path("./data"), description="Data directory")
    templates_dir: Path = Field(default=Path("./templates"), description="Templates directory")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings
