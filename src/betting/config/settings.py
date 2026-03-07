# Purpose: Application configuration and environment variables.

import os
from typing import Dict
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # The Odds API
    ODDS_API_KEY: str
    ODDS_API_BASE_URL: str
    
    # Database
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
    DB_HOST: str
    DB_PORT: str
    
    # Defaults
    DEFAULT_BANKROLL: float
    DEFAULT_KELLY_FRACTION: float
    DEFAULT_MIN_EV: float
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    @property
    def db_config(self) -> Dict[str, str]:
        """Get database configuration as dict"""
        return {
            'dbname': self.DB_NAME,
            'user': self.DB_USER,
            'password': self.DB_PASSWORD,
            'host': self.DB_HOST,
            'port': self.DB_PORT
        }


# Global settings instance
settings = Settings()
