import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from typing import Dict

from betting.config.settings import settings
from betting.domain.models.transaction import Transaction


class TransactionRepository:
    """Repository for deposit/withdrawal transactions."""

    def __init__(self, db_config: dict = None):
        self.db_config = db_config or settings.db_config

    @contextmanager
    def get_connection(self):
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

    def save(self, txn: Transaction) -> int:
        """Insert a transaction and return its txn_id."""
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO transactions (book, txn_type, amount, note, txn_date)
                    VALUES (%s, %s, %s, %s, COALESCE(%s, CURRENT_TIMESTAMP))
                    RETURNING txn_id
                    """,
                    (txn.book, txn.txn_type, txn.amount, txn.note, txn.txn_date),
                )
                return cur.fetchone()[0]

    def get_book_totals(self) -> Dict[str, Dict[str, float]]:
        """
        Get total deposited and withdrawn per book.

        Returns:
            Dict keyed by book name with 'total_deposited' and 'total_withdrawn'.
        """
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT
                        book,
                        COALESCE(SUM(amount) FILTER (WHERE txn_type = 'deposit'), 0) as total_deposited,
                        COALESCE(SUM(amount) FILTER (WHERE txn_type = 'withdrawal'), 0) as total_withdrawn
                    FROM transactions
                    GROUP BY book
                """)
                rows = cur.fetchall()
                return {
                    row['book']: {
                        'total_deposited': float(row['total_deposited']),
                        'total_withdrawn': float(row['total_withdrawn']),
                    }
                    for row in rows
                }
