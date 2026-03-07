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
