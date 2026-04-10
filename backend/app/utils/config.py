"""
Configuration utilities
"""

import os
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration"""
    
    # Database
    DATABASE_PATH = os.getenv("DATABASE_PATH", "database/sentinel_x_omega.db")
    
    # Models
    MODELS_DIR = os.getenv("MODELS_DIR", "models")
    MAX_LOADED_MODELS = int(os.getenv("MAX_LOADED_MODELS", "5"))
    
    # API
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    API_DEBUG = os.getenv("API_DEBUG", "false").lower() == "true"
    
    # Security
    SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", "logs/sentinel_x_omega.log")
    
    # Performance
    MAX_CONCURRENT_EXECUTIONS = int(os.getenv("MAX_CONCURRENT_EXECUTIONS", "3"))
    EXECUTION_TIMEOUT = int(os.getenv("EXECUTION_TIMEOUT", "300"))  # 5 minutes
    
    @classmethod
    def get_config_dict(cls) -> Dict[str, Any]:
        """Get configuration as dictionary"""
        return {
            key: getattr(cls, key)
            for key in dir(cls)
            if not key.startswith("_") and not callable(getattr(cls, key))
        }
    
    @classmethod
    def ensure_directories(cls):
        """Ensure necessary directories exist"""
        directories = [
            Path(cls.DATABASE_PATH).parent,
            Path(cls.MODELS_DIR),
            Path(cls.LOG_FILE).parent,
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
