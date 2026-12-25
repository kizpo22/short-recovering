"""Binance Public API data provider for Short Recovering Scanner."""
import aiohttp
import asyncio
import time
import json
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

SPOT_WS = "wss://stream.binance.com:9443/ws"
FUTURES_WS = "wss://fstream.binance.com/market/ws"

class BinanceProvider:
    """Binance API data provider."""
    
    def __init__(self, rate_limit_per_second: float = 5.0):
        self.rate_limit_per_second = rate_limit_per_second
        self.last_request_time = 0
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def _ensure_session(self):
        """Ensure aiohttp session exists."""
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(
                headers={"User-Agent": "Short-Recovering-Scanner/1.0"}
            )
    
    async def _rate_limit(self):
        """Apply rate limiting."""
        elapsed = time.time() - self.last_request_time
        min_interval = 1.0 / self.rate_limit_per_second
        if elapsed < min_interval:
            await asyncio.sleep(min_interval - elapsed)
        self.last_request_time = time.time()
    
    async def _get(self, path: str, params: Dict = None) -> Dict[str, Any]:
        """Make GET request to Binance API."""
        await self._rate_limit()
        await self._ensure_session()
        
        url = f"https://api.binance.com{path}"
        params = params or {}
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return {"success": True, "data": data, "status": response.status}
                elif response.status == 429:
                    return {"success": False, "error": "rate_limited", "status": response.status}
                else:
                    text = await response.text()
                    return {"success": False, "error": f"http_{response.status}", "detail": text[:200]}
        except asyncio.TimeoutError:
            return {"success": False, "error": "timeout"}
        except aiohttp.ClientError as e:
            return {"success": False, "error": f"client_error: {str(e)}"}
    
    # Spot ticker price
    async def get_spot_price(self, symbol: str = "BTCUSDT") -> Dict[str, Any]:
        """Get spot price for symbol."""
        result = await self._get("/api/v3/ticker/price", {"symbol": symbol})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "price": float(data["price"]),
                "symbol": data["symbol"]
            }
        return result
    
    async def get_spot_ticker(self, symbol: str = "BTCUSDT") -> Dict[str, Any]:
        """Get spot ticker 24h change."""
        result = await self._get("/api/v3/ticker/24h", {"symbol": symbol})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "price_change_percent": float(data["priceChangePercent"]),
                "price_change": float(data["priceChange"]),
                "weighted_avg_price": float(data["weightedAvgPrice"]),
                "last_price": float(data["lastPrice"]),
                "volume": float(data["volume"]),
                "quote_volume": float(data["quoteVolume"]),
                "open_price": float(data["openPrice"]),
                "high_price": float(data["highPrice"]),
                "low_price": float(data["lowPrice"]),
                "timestamp": data["closeTime"]
            }
        return result
    
    # Futures ticker
    async def get_futures_price(self, symbol: str = "BTCUSDT") -> Dict[str, Any]:
        """Get futures price for symbol."""
        result = await self._get("/api/v3/ticker/price", {"symbol": symbol})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "price": float(data["price"]),
                "symbol": data["symbol"]
            }
        return result
    
    async def get_futures_ticker(self, symbol: str = "BTCUSDT") -> Dict[str, Any]:
        """Get futures ticker 24h change."""
        result = await self._get("/api/v3/ticker/24h", {"symbol": symbol})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "price_change_percent": float(data["priceChangePercent"]),
                "price_change": float(data["priceChange"]),
                "weighted_avg_price": float(data["weightedAvgPrice"]),
                "last_price": float(data["lastPrice"]),
                "volume": float(data["volume"]),
                "quote_volume": float(data["quoteVolume"]),
                "open_price": float(data["openPrice"]),
                "high_price": float(data["highPrice"]),
                "low_price": float(data["lowPrice"]),
                "timestamp": data["closeTime"]
            }
        return result
    
    # Aggregate trade CVD calculation
    async def get_aggregate_trades(self, symbol: str = "BTCUSDT", limit: int = 500) -> Dict[str, Any]:
        """Get aggregate trades for CVD calculation."""
        result = await self._get("/api/v3/aggTrades", {"symbol": symbol, "limit": limit})
        if result["success"]:
            trades = result["data"]
            # Calculate CVD: cumulative aggressive buy - aggressive sell
            # For each trade, we need to determine if buyer or seller was aggressive
            # BUY market orders = aggressive buy, SELL market orders = aggressive sell
            # In aggregate trades, m=1 means buyer took ask (aggressive buy)
            # m=0 means seller took bid (aggressive sell)
            
            cumulative_buy = 0.0
            cumulative_sell = 0.0
            
            for trade in trades:
                trade_price = float(trade["p"])
                trade_qty = float(trade["q"])
                # m=1: market buy (aggressive buy), m=0: market sell (aggressive sell)
                if trade.get("m"):  # buyer is aggressive (took ask)
                    cumulative_buy += trade_price * trade_qty
                else:  # seller is aggressive (took bid)
                    cumulative_sell += trade_price * trade_qty
            
            return {
                "success": True,
                "cumulative_buy": cumulative_buy,
                "cumulative_sell": cumulative_sell,
                "cvd": cumulative_buy - cumulative_sell,
                "trade_count": len(trades),
                "symbol": symbol
            }
        return result
    
    # Kline/candlestick data
    async def get_klines(self, symbol: str = "BTCUSDT", interval: str = "1m", limit: int = 100) -> Dict[str, Any]:
        """Get candlestick data."""
        result = await self._get("/api/v3/klines", {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        })
        if result["success"]:
            candles = result["data"]
            # Format: [open_time, open, high, low, close, volume, close_time, quote_asset_volume, ...]
            formatted = []
            for candle in candles:
                formatted.append({
                    "timestamp": candle[0],
                    "open": float(candle[1]),
                    "high": float(candle[2]),
                    "low": float(candle[3]),
                    "close": float(candle[4]),
                    "volume": float(candle[5]),
                    "quote_volume": float(candle[8]),
                    "taker_buy_base_vol": float(candle[9]) if len(candle) > 9 else 0,
                    "taker_buy_quote_vol": float(candle[10]) if len(candle) > 10 else 0,
                    "is_final": candle[6] == candle[6]  # sanity check
                })
            return {
                "success": True,
                "candles": formatted,
                "symbol": symbol,
                "interval": interval
            }
        return result
    
    # Order book for CVD inference
    async def get_order_book(self, symbol: str = "BTCUSDT", limit: int = 100) -> Dict[str, Any]:
        """Get order book data."""
        result = await self._get("/api/v3/depth", {"symbol": symbol, "limit": limit})
        if result["success"]:
            book = result["data"]
            return {
                "success": True,
                "bids": [[float(price), float(qty)] for price, qty in book["bids"][:50]],
                "asks": [[float(price), float(qty)] for price, qty in book["asks"][:50]],
                "timestamp": book["lastUpdateId"]
            }
        return result
    
    async def close(self):
        """Close the HTTP session."""
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None