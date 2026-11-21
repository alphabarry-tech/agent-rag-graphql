from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    database_url: str = Field(default=...)  # obligatoire, lu depuis DATABASE_URL
    voyage_api_key: SecretStr = Field(default=...)
    embedding_model: str = "voyage-4"
    groq_api_key: SecretStr = Field(default=...)
    chat_model: str = "groq/openai/gpt-oss-120b"
