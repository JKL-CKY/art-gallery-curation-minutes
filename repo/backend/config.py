from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    hf_token: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    class Config:
        env_file = ".env"


settings = Settings()
