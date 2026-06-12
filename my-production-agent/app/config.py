import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # TODO: Define all config
    # Chúng ta sử dụng biến môi trường (environment variables) để định cấu hình cho app (12-factor)
    
    # Server configuration
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    environment: str = os.getenv("ENVIRONMENT", "development")
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    
    app_name: str = os.getenv("APP_NAME", "Production AI Agent")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    
    # Storage
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # LLM
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    
    # Security & Gateway Config
    agent_api_key: str = os.getenv("AGENT_API_KEY", "dev-key-change-me")
    allowed_origins: list = os.getenv("ALLOWED_ORIGINS", "*").split(",")
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))
    daily_budget_usd: float = float(os.getenv("DAILY_BUDGET_USD", "10.0"))

    class Config:
        env_file = ".env"

settings = Settings()

# Validation cơ bản ở production
if settings.environment == "production":
    if settings.agent_api_key == "dev-key-change-me":
        raise ValueError("Lỗi: AGENT_API_KEY phải được cung cấp ở môi trường production!")
