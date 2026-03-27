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
                        game_id VARCHAR(255),
                        home_team VARCHAR(255),
                        away_team VARCHAR(255),
                        commence_time TIMESTAMP,
                        bet_team VARCHAR(255),
                        bookmaker VARCHAR(100) NOT NULL,
                        odds DECIMAL(10, 2) NOT NULL,
                        stake DECIMAL(10, 2) NOT NULL,
                        win_probability DECIMAL(5, 4),
                        expected_value DECIMAL(10, 4),
                        description TEXT,
                        placed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        result VARCHAR(20),
                        profit_loss DECIMAL(10, 2),
                        settled_at TIMESTAMP,
                        sport VARCHAR(10),
                        CONSTRAINT chk_result CHECK (result IN ('won', 'lost', 'push', 'pending', NULL))
                    )
                """)

                # Migrations for existing tables
                cur.execute("ALTER TABLE bets ADD COLUMN IF NOT EXISTS sport VARCHAR(10)")
                cur.execute("ALTER TABLE bets ADD COLUMN IF NOT EXISTS description TEXT")
                # Relax NOT NULL constraints for manual bet recording
                cur.execute("ALTER TABLE bets ALTER COLUMN game_id DROP NOT NULL")
                cur.execute("ALTER TABLE bets ALTER COLUMN home_team DROP NOT NULL")
                cur.execute("ALTER TABLE bets ALTER COLUMN away_team DROP NOT NULL")
                cur.execute("ALTER TABLE bets ALTER COLUMN commence_time DROP NOT NULL")
                cur.execute("ALTER TABLE bets ALTER COLUMN bet_team DROP NOT NULL")
                
                # Create transactions table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS transactions (
                        txn_id SERIAL PRIMARY KEY,
                        book VARCHAR(100) NOT NULL,
                        txn_type VARCHAR(20) NOT NULL,
                        amount DECIMAL(10, 2) NOT NULL,
                        note TEXT,
                        txn_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        CONSTRAINT chk_book CHECK (book IN ('draftkings', 'fanduel', 'betmgm', 'caesars')),
                        CONSTRAINT chk_txn_type CHECK (txn_type IN ('deposit', 'withdrawal'))
                    )
                """)

                # Create indexes
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_bets_placed_at ON bets(placed_at DESC)
                """)
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_bets_result ON bets(result)
                """)
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_bets_sport ON bets(sport)
                """)
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_transactions_book ON transactions(book)
                """)
                
                conn.commit()
                self.console.print("[green]Database initialized successfully![/green]")
        except Exception as e:
            self.console.print(f"[red]Error: {str(e)}[/red]")
            self.console.print("\n[yellow]Make sure PostgreSQL is running.[/yellow]")
        finally:
            if conn:
                conn.close()
