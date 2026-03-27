# PURPOSE: Repository for bet database operations

from typing import List, Optional
from datetime import datetime, timedelta
import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from betting.domain.models.bet import PlacedBet
from betting.config.settings import settings


class BetRepository:
    """Repository for managing bets in PostgreSQL"""
    
    def __init__(self, db_config: dict = None):
        self.db_config = db_config or settings.db_config
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = None
        try:
            conn = psycopg2.connect(**self.db_config)
            yield conn
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if conn:
                conn.close()
    
    def save(self, bet) -> int:
        """
        Save a bet to the database
        
        Args:
            bet: PlacedBet object to save
        
        Returns:
            bet_id of the saved bet
        """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO bets (
                        game_id, home_team, away_team, commence_time, bet_team,
                        bookmaker, odds, stake, win_probability, expected_value,
                        description, placed_at, result, profit_loss, settled_at, sport
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                    ) RETURNING bet_id
                """, (
                    bet.game_id, bet.home_team, bet.away_team, bet.commence_time,
                    bet.bet_team, bet.bookmaker, bet.odds, bet.stake,
                    bet.win_probability, bet.expected_value, bet.description,
                    bet.placed_at, bet.result or 'pending', bet.profit_loss,
                    bet.settled_at, bet.sport
                ))
                bet_id = cur.fetchone()[0]
                return bet_id
    
    def find_pending(self) -> List:
        """Find all pending bets"""
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT * FROM bets 
                    WHERE result = 'pending' OR result IS NULL
                    ORDER BY commence_time ASC
                """)
                rows = cur.fetchall()
                from betting.domain.models.bet import PlacedBet
                return [PlacedBet(**dict(row)) for row in rows]
    
    def update_result(self, bet_id: int, result: str, profit_loss: float) -> None:
        """Update bet result"""
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE bets 
                    SET result = %s, profit_loss = %s, settled_at = %s
                    WHERE bet_id = %s
                """, (result, profit_loss, datetime.now(), bet_id))
    
    def find_by_date_range(
        self, 
        days: int = 30, 
        result_filter: Optional[str] = None
    ) -> List:
        """Find bets within a date range"""
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                query = """
                    SELECT * FROM bets 
                    WHERE placed_at >= %s
                """
                params = [datetime.now() - timedelta(days=days)]
                
                if result_filter:
                    query += " AND result = %s"
                    params.append(result_filter)
                
                query += " ORDER BY placed_at DESC"
                
                cur.execute(query, params)
                rows = cur.fetchall()
                from betting.domain.models.bet import PlacedBet
                return [PlacedBet(**dict(row)) for row in rows]
