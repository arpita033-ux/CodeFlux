"""
Application configuration for offline mode
"""

import os
from pathlib import Path
from typing import Optional

class Config:
    """Application configuration"""
    
    # Offline mode flag
    OFFLINE_MODE: bool = os.getenv("OFFLINE_MODE", "true").lower() == "true"
    
    # Database configuration
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "database/sentinel_x_omega.db")
    
    # Models directory
    MODELS_DIR: str = os.getenv("MODELS_DIR", "models")
    
    # Temp directory
    TEMP_DIR: str = os.getenv("TEMP_DIR", "temp")
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "logs/sentinel_x_omega.log")
    
    # API configuration
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    
    # Transformers cache (disabled in offline mode)
    TRANSFORMERS_CACHE: Optional[str] = None if OFFLINE_MODE else os.getenv("TRANSFORMERS_CACHE")
    
    # Disable online model downloads
    DISABLE_DOWNLOADS: bool = OFFLINE_MODE
    
    # Network blocking
    BLOCK_NETWORK_CALLS: bool = OFFLINE_MODE
    
    @classmethod
    def is_offline(cls) -> bool:
        """Check if running in offline mode"""
        return cls.OFFLINE_MODE
    
    @classmethod
    def get_model_path(cls, model_type: str, model_name: str) -> Path:
        """Get local model path"""
        return Path(cls.MODELS_DIR) / model_type / model_name
