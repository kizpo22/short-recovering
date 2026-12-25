"""AlgoSys Public API data provider for Short Recovering Scanner."""
import aiohttp
import asyncio
import time
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

BASE_URL = "https://terminal.algosys.ai/api/public/v1"

class AlgoSysProvider:
    """AlgoSys API data provider."""
    
    def __init__(self, rate_limit_per_minute: int = 25):
        self.rate_limit_per_minute = rate_limit_per_minute
        self.last_request_time = 0
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def _ensure_session(self):
        """Ensure aiohttp session exists."""
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)
    
    async def _rate_limit(self):
        """Apply rate limiting."""
        elapsed = time.time() - self.last_request_time
        min_interval = 60.0 / self.rate_limit_per_minute
        if elapsed < min_interval:
            await asyncio.sleep(min_interval - elapsed)
        self.last_request_time = time.time()
    
    async def _get(self, endpoint: str, params: Dict = None) -> Dict[str, Any]:
        """Make GET request to AlgoSys API."""
        await self._ensure_session()
        await self._rate_limit()
        
        url = f"{BASE_URL}/{endpoint}"
        headers = {
            "Accept": "application/json",
            "User-Agent": "Short-Recovering-Scanner/1.0"
        }
        
        try:
            async with self.session.get(url, headers=headers) as response:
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
    
    # CVD endpoint
    async def get_cvd(self, symbol: str, window: int = 180) -> Dict[str, Any]:
        """Get CVD data for symbol.
        
        Endpoint: GET /cvd?symbol=BTC&window=180
        """
        await self._rate_limit()
        result = await self._get("cvd", {"symbol": symbol, "window": window})
        if result["success"]:
            data = result["data"]
            # Ensure spot and perpetual CVD are separate
            spot_cvd = data.get("spot_cvd", [])
            perp_cvd = data.get("perpetual_cvd", [])
            if not isinstance(spot_cvd, list):
                spot_cvd = []
            if not isinstance(perp_cvd, list):
                perp_cvd = []
            return {
                "success": True,
                "spot_cvd": spot_cvd,
                "perpetual_cvd": perp_cvd,
                "timestamp": data.get("timestamp"),
                "window": data.get("window", window)
            }
        return result
    
    # Open Interest endpoints
    async def get_oi(self, limit: int = 50) -> Dict[str, Any]:
        """Get Open Interest data.
        
        Endpoint: GET /oi?limit=50
        """
        await self._rate_limit()
        result = await self._get("oi", {"limit": limit})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "oi_data": data.get("oi", []),
                "exchange_oi": data.get("exchange_oi", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def get_oi_venues(self, coin: str = "BTC", range: str = "7d", unit: str = "coins") -> Dict[str, Any]:
        """Get OI by venue.
        
        Endpoint: GET /oi-venues?coin=BTC&range=7d&unit=coins
        """
        await self._rate_limit()
        result = await self._get("oi-venues", {"coin": coin, "range": range, "unit": unit})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "oi_venues": data.get("venues", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def get_oi_coin(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get OI for specific coin.
        
        Endpoint: GET /oi-coin?coin=BTC
        """
        await self._rate_limit()
        result = await self._get("oi-coin", {"coin": coin})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "oi_coin": data.get("oi", 0),
                "usd_oi": data.get("usd_oi", 0),
                "timestamp": data.get("timestamp")
            }
        return result
    
    # Funding Rate endpoints
    async def get_funding(self) -> Dict[str, Any]:
        """Get current funding rate.
        
        Endpoint: GET /funding
        """
        await self._rate_limit()
        result = await self._get("funding")
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "funding_rate": data.get("funding_rate", 0),
                "exchange": data.get("exchange"),
                "symbol": data.get("symbol"),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def get_funding_history(self, symbol: str = None, limit: int = 100) -> Dict[str, Any]:
        """Get funding rate history.
        
        Endpoint: GET /funding/history
        """
        await self._rate_limit()
        params = {"limit": limit}
        if symbol:
            params["symbol"] = symbol
        result = await self._get("funding/history", params)
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "history": data.get("history", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    # Market data endpoints
    async def get_coins(self, limit: int = 100) -> Dict[str, Any]:
        """Get coins list.
        
        Endpoint: GET /coins?limit=100
        """
        await self._rate_limit()
        result = await self._get("coins", {"limit": limit})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "coins": data.get("coins", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def get_market(self) -> Dict[str, Any]:
        """Get market data.
        
        Endpoint: GET /market
        """
        await self._rate_limit()
        result = await self._get("market")
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "markets": data.get("markets", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def get_screener(self, limit: int = 100) -> Dict[str, Any]:
        """Get screener data.
        
        Endpoint: GET /screener?limit=100
        """
        await self._rate_limit()
        result = await self._get("screener", {"limit": limit})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "screener": data.get("screener", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def get_volume(self, limit: int = 50) -> Dict[str, Any]:
        """Get volume data.
        
        Endpoint: GET /volume?limit=50
        """
        await self._rate_limit()
        result = await self._get("volume", {"limit": limit})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "volume": data.get("volume", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def get_liquidations(self, window: str = "24", limit: int = 20) -> Dict[str, Any]:
        """Get liquidation data.
        
        Endpoint: GET /liquidations?window=24&limit=20
        """
        await self._rate_limit()
        result = await self._get("liquidations", {"window": window, "limit": limit})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "liquidations": data.get("liquidations", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def get_candles(self, symbol: str, tf: str = "1h", limit: int = 100) -> Dict[str, Any]:
        """Get candlestick data.
        
        Endpoint: GET /candles?symbol=BTC&tf=1h&limit=100
        """
        await self._rate_limit()
        result = await self._get("candles", {"symbol": symbol, "tf": tf, "limit": limit})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "candles": data.get("candles", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def get_trades(self, symbol: str = "BTC", limit: int = 50) -> Dict[str, Any]:
        """Get recent trades.
        
        Endpoint: GET /trades?symbol=BTC&limit=50
        """
        await self._rate_limit()
        result = await self._get("trades", {"symbol": symbol, "limit": limit})
        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "trades": data.get("trades", []),
                "timestamp": data.get("timestamp")
            }
        return result
    
    async def close(self):
        """Close the HTTP session."""
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None