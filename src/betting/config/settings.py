# Purpose: Application configuration and environment variables.

import os
from typing import Dict, Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # The Odds API
    ODDS_API_KEY: str  # Required - no default
    ODDS_API_BASE_URL: str = "https://api.the-odds-api.com/v4"

    # Database
    DB_NAME: str = "kelly_bets"
    DB_USER: str = "postgres"
    DB_PASSWORD: str  # Required - no default
    DB_HOST: str = "localhost"
    DB_PORT: str = "5432"

    # Defaults
    DEFAULT_BANKROLL: float = 1000.0
    DEFAULT_KELLY_FRACTION: float = 0.25
    DEFAULT_MIN_EV: float = 1.0

    # Per-sport Kelly fractions (default to global DEFAULT_KELLY_FRACTION)
    KELLY_MLB: Optional[float] = None
    KELLY_NBA: Optional[float] = None
    KELLY_NFL: Optional[float] = None
    KELLY_NHL: Optional[float] = None
    KELLY_NCAAF: Optional[float] = None

    # Third-party picks
    THIRD_PARTY_WIN_PROB: float = 0.60

    # Supported sportsbooks
    SUPPORTED_BOOKS: list = ['draftkings', 'fanduel', 'betmgm', 'caesars']
    BOOK_SHORT_CODES: dict = {
        'dk': 'draftkings',
        'fd': 'fanduel',
        'mg': 'betmgm',
        'cz': 'caesars',
    }
    BOOK_DISPLAY_NAMES: dict = {
        'draftkings': 'DraftKings',
        'fanduel': 'FanDuel',
        'betmgm': 'BetMGM',
        'caesars': 'Caesars',
    }
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    def get_kelly_fraction(self, sport: str) -> float:
        """Get Kelly fraction for a specific sport, falling back to global default."""
        sport_map = {
            'MLB': self.KELLY_MLB,
            'NBA': self.KELLY_NBA,
            'NFL': self.KELLY_NFL,
            'NHL': self.KELLY_NHL,
            'NCAAF': self.KELLY_NCAAF,
        }
        fraction = sport_map.get(sport.upper())
        return fraction if fraction is not None else self.DEFAULT_KELLY_FRACTION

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
