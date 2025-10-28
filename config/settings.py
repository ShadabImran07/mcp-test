from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/code_analysis"
    redis_url: str = "redis://localhost:6379"
    
    # OpenAI API (instead of Azure OpenAI)
    openai_api_key: str
    openai_model: str = "gpt-3.5-turbo"  # or "gpt-4" for better results
    
    # Langfuse
    langfuse_public_key: str
    langfuse_secret_key: str
    langfuse_host: str = "https://cloud.langfuse.com"
    
    # JWT
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # File Upload
    max_file_size_mb: int = 100
    upload_dir: str = "./uploads"
    temp_dir: str = "./temp"
    
    # GitHub Integration
    github_token: str = ""
    
    # Application
    debug: bool = True
    cors_origins: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Global settings instance
settings = Settings()
