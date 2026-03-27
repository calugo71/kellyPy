# PURPOSE: Repository for performance statistics

import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from betting.domain.models.stats import PerformanceStats
from betting.config.settings import settings


class StatsRepository:
    """Repository for performance statistics"""
    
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
    
    def get_performance_stats(self):
        """Calculate performance statistics from database"""
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT 
                        COUNT(*) as total_bets,
                        COUNT(*) FILTER (WHERE result = 'won') as wins,
                        COUNT(*) FILTER (WHERE result = 'lost') as losses,
                        COUNT(*) FILTER (WHERE result = 'push') as pushes,
                        COUNT(*) FILTER (WHERE result = 'pending') as pending,
                        COALESCE(SUM(stake), 0) as total_staked,
                        COALESCE(SUM(profit_loss), 0) as total_profit_loss,
                        COALESCE(AVG(profit_loss) FILTER (WHERE result IN ('won', 'lost', 'push')), 0) as avg_profit_per_bet
                    FROM bets
                """)
                row = dict(cur.fetchone())
                from betting.domain.models.stats import PerformanceStats
                return PerformanceStats(**row)

    def get_per_book_bet_stats(self):
        """Get win/loss/push counts and net P/L grouped by bookmaker."""
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT
                        bookmaker,
                        COUNT(*) as total_bets,
                        COUNT(*) FILTER (WHERE result = 'won') as wins,
                        COUNT(*) FILTER (WHERE result = 'lost') as losses,
                        COUNT(*) FILTER (WHERE result = 'push') as pushes,
                        COALESCE(SUM(profit_loss), 0) as net_pl,
                        COALESCE(SUM(stake), 0) as total_staked
                    FROM bets
                    WHERE result IN ('won', 'lost', 'push')
                    GROUP BY bookmaker
                """)
                return {row['bookmaker']: dict(row) for row in cur.fetchall()}

    def get_per_sport_stats(self):
        """Get win/loss/push counts and P/L grouped by sport."""
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT
                        COALESCE(sport, 'unknown') as sport,
                        COUNT(*) as total,
                        COUNT(*) FILTER (WHERE result = 'won') as wins,
                        COUNT(*) FILTER (WHERE result = 'lost') as losses,
                        COUNT(*) FILTER (WHERE result = 'push') as pushes,
                        COALESCE(SUM(stake), 0) as staked,
                        COALESCE(SUM(profit_loss), 0) as pl
                    FROM bets
                    WHERE result IN ('won', 'lost', 'push')
                    GROUP BY COALESCE(sport, 'unknown')
                    ORDER BY sport
                """)
                return {row['sport']: dict(row) for row in cur.fetchall()}

    def get_yesterday_pl(self):
        """Get yesterday's P/L by bookmaker."""
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT
                        bookmaker,
                        COALESCE(SUM(profit_loss), 0) as yesterday_pl
                    FROM bets
                    WHERE settled_at::date = CURRENT_DATE - INTERVAL '1 day'
                      AND result IN ('won', 'lost', 'push')
                    GROUP BY bookmaker
                """)
                return {row['bookmaker']: float(row['yesterday_pl']) for row in cur.fetchall()}
