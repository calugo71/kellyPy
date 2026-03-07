# PURPOSE: Database initialization and migrations

import psycopg2
from rich.console import Console
from betting.config.settings import settings


class DatabaseConnection:
    """Manages database initialization and migrations"""
    
    def __init__(self, db_config: dict = None):
        self.db_config = db_config or settings.db_config
        self.console = Console()
    
    def init_database(self) -> None:
        """Initialize database tables"""
        try:
            conn = psycopg2.connect(**self.db_config)
            with conn.cursor() as cur:
                # Create bets table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS bets (
                        bet_id SERIAL PRIMARY KEY,
                        game_id VARCHAR(255) NOT NULL,
                        home_team VARCHAR(255) NOT NULL,
                        away_team VARCHAR(255) NOT NULL,
                        commence_time TIMESTAMP NOT NULL,
                        bet_team VARCHAR(255) NOT NULL,
                        bookmaker VARCHAR(100) NOT NULL,
                        odds DECIMAL(10, 2) NOT NULL,
                        stake DECIMAL(10, 2) NOT NULL,
                        win_probability DECIMAL(5, 4),
                        expected_value DECIMAL(10, 4),
                        placed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        result VARCHAR(20),
                        profit_loss DECIMAL(10, 2),
                        settled_at TIMESTAMP,
                        CONSTRAINT chk_result CHECK (result IN ('won', 'lost', 'push', 'pending', NULL))
                    )
                """)
                
                # Create indexes
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_bets_placed_at ON bets(placed_at DESC)
                """)
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_bets_result ON bets(result)
                """)
                
                conn.commit()
                self.console.print("[green]Database initialized successfully![/green]")
        except Exception as e:
            self.console.print(f"[red]Error: {str(e)}[/red]")
            self.console.print("\n[yellow]Make sure PostgreSQL is running.[/yellow]")
        finally:
            if conn:
                conn.close()
