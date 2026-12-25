"""Database models for Short Recovering Scanner."""
import sqlite3
from typing import Dict, Any, List

class Database:
    """Database access layer."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
    
    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_signal_history(self, symbol: str, limit: int = 100) -> List[Dict]:
        """Get signal history for a symbol."""
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            "SELECT * FROM signal_history WHERE symbol = ? ORDER BY timestamp DESC LIMIT ?",
            (symbol, limit)
        )
        rows = c.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_all_signal_history(self, limit: int = 1000) -> List[Dict]:
        """Get all signal history."""
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            "SELECT * FROM signal_history ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        )
        rows = c.fetchall()
        conn.close()
        return [dict(row) for row in rows]