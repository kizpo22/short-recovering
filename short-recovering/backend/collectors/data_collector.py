"""Data collector for Short Recovering Scanner."""
import asyncio
import json
import os
import sqlite3
import time
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

from backend.data_providers.algosys import AlgoSysProvider
from backend.data_providers.binance import BinanceProvider

logger = logging.getLogger(__name__)


class DataCollector:
    """Background data collector that polls APIs and persists historical data."""
    
    def __init__(self, db_path: str = "data/collector.db"):
        self.db_path = db_path
        self.algosys = AlgoSysProvider()
        self.binance = BinanceProvider()
        self.running = False
        self.collection_interval = 15  # seconds between collections
        
        # Ensure data directory exists
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        
        # Initialize database
        self._init_db()
    
    def _init_db(self):
        """Initialize SQLite database for historical data storage."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # CVD historical data
        c.execute('''CREATE TABLE IF NOT EXISTS spot_cvd_history (
            symbol TEXT,
            timestamp REAL,
            spot_cvd REAL,
            PRIMARY KEY (symbol, timestamp)
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS perpetual_cvd_history (
            symbol TEXT,
            timestamp REAL,
            perpetual_cvd REAL,
            PRIMARY KEY (symbol, timestamp)
        )''')
        
        # Open Interest historical data
        c.execute('''CREATE TABLE IF NOT EXISTS oi_history (
            symbol TEXT,
            timestamp REAL,
            oi REAL,
            usd_oi REAL,
            PRIMARY KEY (symbol, timestamp)
        )''')
        
        # Funding rate historical data
        c.execute('''CREATE TABLE IF NOT EXISTS funding_history (
            symbol TEXT,
            timestamp REAL,
            funding_rate REAL,
            exchange TEXT,
            PRIMARY KEY (symbol, timestamp)
        )''')
        
        # Market snapshot data
        c.execute('''CREATE TABLE IF NOT EXISTS market_snapshots (
            symbol TEXT,
            timestamp REAL,
            price REAL,
            price_change_24h REAL,
            volume REAL,
            PRIMARY KEY (symbol, timestamp)
        )''')
        
        # Detection signal history
        c.execute('''CREATE TABLE IF NOT EXISTS signal_history (
            symbol TEXT,
            timestamp REAL,
            state TEXT,
            short_covering_score REAL,
            short_squeeze_score REAL,
            pattern TEXT,
            PRIMARY KEY (symbol, timestamp)
        )''')
        
        conn.commit()
        conn.close()
    
    def _get_conn(self):
        """Get a new database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    # --- CVD Collection ---
    
    async def collect_spot_cvd(self, symbol: str, window: int = 180) -> Optional[Dict]:
        """Collect Spot CVD from AlgoSys and persist."""
        result = await self.algosys.get_cvd(symbol, window)
        if result["success"] and result["spot_cvd"]:
            # Find the most recent entry
            cvd_values = result["spot_cvd"]
            if cvd_values:
                last_entry = cvd_values[-1]
                timestamp = last_entry.get("timestamp") or time.time()
                cvd_value = last_entry.get("cvd", 0) or last_entry.get("value", 0)
                
                conn = self._get_conn()
                c = conn.cursor()
                c.execute(
                    "INSERT OR REPLACE INTO spot_cvd_history (symbol, timestamp, spot_cvd) VALUES (?, ?, ?)",
                    (symbol, timestamp, cvd_value)
                )
                conn.commit()
                conn.close()
                return {"symbol": symbol, "spot_cvd": cvd_value, "timestamp": timestamp, "window": window}
        return None
    
    async def collect_perpetual_cvd(self, symbol: str, window: int = 180) -> Optional[Dict]:
        """Collect Perpetual Futures CVD from AlgoSys and persist."""
        result = await self.algosys.get_cvd(symbol, window)
        if result["success"] and result["perpetual_cvd"]:
            cvd_values = result["perpetual_cvd"]
            if cvd_values:
                last_entry = cvd_values[-1]
                timestamp = last_entry.get("timestamp") or time.time()
                cvd_value = last_entry.get("cvd", 0) or last_entry.get("value", 0)
                
                conn = self._get_conn()
                c = conn.cursor()
                c.execute(
                    "INSERT OR REPLACE INTO perpetual_cvd_history (symbol, timestamp, perpetual_cvd) VALUES (?, ?, ?)",
                    (symbol, timestamp, cvd_value)
                )
                conn.commit()
                conn.close()
                return {"symbol": symbol, "perpetual_cvd": cvd_value, "timestamp": timestamp, "window": window}
        return None
    
    # --- Open Interest Collection ---
    
    async def collect_oi(self, symbol: str) -> Optional[Dict]:
        """Collect Open Interest from AlgoSys and persist own history."""
        # Try AlgoSys first
        result = await self.algosys.get_oi_coin(symbol)
        if result["success"] and result["oi_coin"]:
            oi = result["oi_coin"]["oi"]
            usd_oi = result["oi_coin"]["usd_oi"]
            timestamp = result["oi_coin"].get("timestamp") or time.time()
            
            conn = self._get_conn()
            c = conn.cursor()
            c.execute(
                "INSERT OR REPLACE INTO oi_history (symbol, timestamp, oi, usd_oi) VALUES (?, ?, ?, ?)",
                (symbol, timestamp, oi, usd_oi)
            )
            conn.commit()
            conn.close()
            return {"symbol": symbol, "oi": oi, "usd_oi": usd_oi, "timestamp": timestamp}
        
        # Fallback: collect from OI venues if coin data not available
        result = await self.algosys.get_oi_venues(coin=symbol)
        if result["success"] and result["oi_venues"]:
            for venue in result["oi_venues"]:
                oi = venue.get("oi", 0)
                timestamp = venue.get("timestamp") or time.time()
                
                conn = self._get_conn()
                c = conn.cursor()
                c.execute(
                    "INSERT OR REPLACE INTO oi_history (symbol, timestamp, oi, usd_oi) VALUES (?, ?, ?, ?)",
                    (symbol, timestamp, oi, 0)
                )
                conn.commit()
                conn.close()
        
        return None
    
    # --- Funding Rate Collection ---
    
    async def collect_funding(self, symbol: str = None) -> Optional[Dict]:
        """Collect funding rate and persist historical snapshots."""
        result = await self.algosys.get_funding()
        if result["success"]:
            funding_rate = result["funding_rate"]
            exchange = result["funding"].get("exchange") or result["funding"].get("exchange", "unknown")
            timestamp = result["funding"].get("timestamp") or time.time()
            
            conn = self._get_conn()
            c = conn.cursor()
            c.execute(
                "INSERT OR REPLACE INTO funding_history (symbol, timestamp, funding_rate, exchange) VALUES (?, ?, ?, ?)",
                (symbol or "UNKNOWN", timestamp, funding_rate, exchange)
            )
            conn.commit()
            conn.close()
            return {"symbol": symbol or "UNKNOWN", "funding_rate": funding_rate, "exchange": exchange, "timestamp": timestamp}
        return None
    
    # --- Market Snapshot Collection ---
    
    async def collect_market_snapshot(self, symbol: str) -> Optional[Dict]:
        """Collect complete market snapshot."""
        # Get price from Binance
        price_result = await self.binance.get_spot_price(f"{symbol}USDT")
        
        # Get 24h ticker
        ticker_result = await self.binance.get_spot_ticker(f"{symbol}USDT")
        
        # Get CVD
        cvd_result = await self.collect_spot_cvd(symbol)
        
        # Get OI
        oi_result = await self.collect_oi(symbol)
        
        # Get funding
        funding_result = await self.collect_funding(symbol)
        
        if price_result["success"]:
            snapshot = {
                "symbol": symbol,
                "price": price_result["price"],
                "price_change_24h": ticker_result["success"] and ticker_result["price_change_percent"] or 0,
                "volume": ticker_result["success"] and ticker_result["volume"] or 0,
                "spot_cvd": cvd_result["spot_cvd"] if cvd_result else 0,
                "oi": oi_result["oi"] if oi_result else 0,
                "funding_rate": funding_result["funding_rate"] if funding_result else 0,
                "timestamp": time.time()
            }
            
            # Persist
            conn = self._get_conn()
            c = conn.cursor()
            c.execute(
                "INSERT OR REPLACE INTO market_snapshots (symbol, timestamp, price, price_change_24h, volume) VALUES (?, ?, ?, ?, ?)",
                (symbol, snapshot["timestamp"], snapshot["price"], snapshot["price_change_24h"], snapshot["volume"])
            )
            conn.commit()
            conn.close()
            
            return snapshot
        
        return None
    
    # --- Historical Collection Runners ---
    
    async def start_periodic_collection(self):
        """Start periodic data collection loop."""
        self.running = True
        logger.info("Starting periodic data collection")
        
        while self.running:
            try:
                # Collect data for major symbols
                symbols = ["BTC", "ETH", "SOL", "ADA", "DOT", "LINK"]
                for symbol in symbols:
                    if not self.running:
                        break
                    await self.collect_market_snapshot(symbol)
                    # Small delay between symbols
                    await asyncio.sleep(1)
                
                # Wait for next collection cycle
                await asyncio.sleep(self.collection_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Collection error: {e}")
                await asyncio.sleep(self.collection_interval)
    
    async def stop_periodic_collection(self):
        """Stop the collection loop."""
        self.running = False
    
    # --- Data retrieval for analysis ---
    
    def get_recent_cvd(self, symbol: str, hours: int = 24) -> List[Dict]:
        """Get recent CVD history from database."""
        conn = self._get_conn()
        c = conn.cursor()
        since = time.time() - (hours * 3600)
        c.execute(
            "SELECT timestamp, spot_cvd FROM spot_cvd_history WHERE symbol = ? AND timestamp > ? ORDER BY timestamp",
            (symbol, since)
        )
        rows = c.fetchall()
        conn.close()
        return [{"timestamp": row["timestamp"], "spot_cvd": row["spot_cvd"]} for row in rows]
    
    def get_recent_oi(self, symbol: str, hours: int = 24) -> List[Dict]:
        """Get recent OI history from database."""
        conn = self._get_conn()
        c = conn.cursor()
        since = time.time() - (hours * 3600)
        c.execute(
            "SELECT timestamp, oi, usd_oi FROM oi_history WHERE symbol = ? AND timestamp > ? ORDER BY timestamp",
            (symbol, since)
        )
        rows = c.fetchall()
        conn.close()
        return [{"timestamp": row["timestamp"], "oi": row["oi"], "usd_oi": row["usd_oi"]} for row in rows]
    
    def get_recent_funding(self, symbol: str, hours: int = 24) -> List[Dict]:
        """Get recent funding rate history."""
        conn = self._get_conn()
        c = conn.cursor()
        since = time.time() - (hours * 3600)
        c.execute(
            "SELECT timestamp, funding_rate, exchange FROM funding_history WHERE symbol = ? AND timestamp > ? ORDER BY timestamp",
            (symbol, since)
        )
        rows = c.fetchall()
        conn.close()
        return [{"timestamp": row["timestamp"], "funding_rate": row["funding_rate"], "exchange": row["exchange"]} for row in rows]
    
    def get_latest_market_snapshot(self, symbol: str) -> Optional[Dict]:
        """Get latest market snapshot."""
        conn = self._get_conn()
        c = conn.cursor()
        c.execute(
            "SELECT * FROM market_snapshots WHERE symbol = ? ORDER BY timestamp DESC LIMIT 1",
            (symbol,)
        )
        row = c.fetchone()
        conn.close()
        if row:
            return dict(row)
        return None
    
    def get_oi_change_percent(self, symbol: str, hours: int = 24) -> float:
        """Calculate OI percentage change over specified hours."""
        history = self.get_recent_oi(symbol, hours)
        if len(history) < 2:
            return 0.0
        
        # Sort by timestamp
        history.sort(key=lambda x: x["timestamp"])
        
        first_oi = history[0]["oi"]
        last_oi = history[-1]["oi"]
        
        if first_oi == 0:
            return 0.0
        
        change_percent = ((last_oi - first_oi) / first_oi) * 100
        return change_percent