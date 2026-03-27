from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class Transaction(BaseModel):
    """A deposit or withdrawal to/from a sportsbook."""
    txn_id: Optional[int] = None
    book: str
    txn_type: str  # 'deposit' or 'withdrawal'
    amount: float
    note: Optional[str] = None
    txn_date: Optional[datetime] = None
