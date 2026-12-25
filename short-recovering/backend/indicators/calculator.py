"""Technical indicators calculator for Short Recovering Scanner."""
import math
from typing import List, Dict, Any, Optional
import statistics

class IndicatorsCalculator:
    """Calculate technical indicators for market analysis."""
    
    @staticmethod
    def calculate_cvd_momentum(cvd_series: List[Dict], window: int = 10) -> Optional[float]:
        """Calculate CVD momentum as rate of change over window periods."""
        if len(cvd_series) < window + 1:
            return None
        
        recent = cvd_series[-window:]
        if len(recent) < 2:
            return 0.0
        
        # Calculate slope of CVD
        values = [entry.get("spot_cvd", 0) or entry.get("perpetual_cvd", 0) or entry.get("cvd", 0) for entry in recent]
        
        if len(values) < 2:
            return 0.0
        
        # Simple momentum: (last - first) / first
        first_val = values[0]
        last_val = values[-1]
        
        if first_val == 0:
            return 0.0
        
        momentum = (last_val - first_val) / abs(first_val)
        return momentum
    
    @staticmethod
    def calculate_rolling_percentile(values: List[float], value: float) -> Optional[float]:
        """Calculate rolling percentile of a value within its historical distribution."""
        if not values or len(values) < 5:
            return None
        
        sorted_values = sorted(values)
        count_below = sum(1 for v in sorted_values if v < value)
        percentile = (count_below / len(sorted_values)) * 100
        return percentile
    
    @staticmethod
    def calculate_robust_zscore(values: List[float]) -> Optional[float]:
        """Calculate robust z-score using median and MAD."""
        if not values or len(values) < 5:
            return None
        
        median = statistics.median(values)
        deviations = [abs(v - median) for v in values]
        mad = statistics.median(deviations)
        
        if mad == 0:
            return 0.0
        
        # Robust z-score: 0.6745 * (value - median) / MAD
        return 0.6745 * (values[-1] - median) / mad
    
    @staticmethod
    def calculate_price_trend(prices: List[float], period: int = 20) -> str:
        """Determine price trend based on recent price action."""
        if len(prices) < period:
            return "INSUFFICIENT_DATA"
        
        recent_prices = prices[-period:]
        
        # Simple linear regression slope
        n = len(recent_prices)
        x = list(range(n))
        
        x_mean = sum(x) / n
        y_mean = sum(recent_prices) / n
        
        numerator = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, recent_prices))
        denominator = sum((xi - x_mean) ** 2 for xi in x)
        
        if denominator == 0:
            return "NEUTRAL"
        
        slope = numerator / denominator
        
        # Normalize by price
        normalized_slope = slope / y_mean
        
        if normalized_slope > 0.001:
            return "UP"
        elif normalized_slope < -0.001:
            return "DOWN"
        else:
            return "NEUTRAL"
    
    @staticmethod
    def detect_higher_lows(series: List[float]) -> bool:
        """Detect if series is making higher lows."""
        if len(series) < 5:
            return False
        
        # Find local lows
        lows = []
        for i in range(1, len(series) - 1):
            if series[i] < series[i-1] and series[i] < series[i+1]:
                lows.append(series[i])
        
        if len(lows) < 2:
            return False
        
        # Check if last two lows are higher
        return lows[-1] > lows[-2]
    
    @staticmethod
    def detect_higher_highs(series: List[float]) -> bool:
        """Detect if series is making higher highs."""
        if len(series) < 5:
            return False
        
        # Find local highs
        highs = []
        for i in range(1, len(series) - 1):
            if series[i] > series[i-1] and series[i] > series[i+1]:
                highs.append(series[i])
        
        if len(highs) < 2:
            return False
        
        # Check if last two highs are higher
        return highs[-1] > highs[-2]
    
    @staticmethod
    def calculate_volatility(prices: List[float], period: int = 20) -> Optional[float]:
        """Calculate price volatility as standard deviation of returns."""
        if len(prices) < period + 1:
            return None
        
        recent_prices = prices[-period-1:]
        returns = []
        for i in range(1, len(recent_prices)):
            if recent_prices[i-1] != 0:
                returns.append((recent_prices[i] - recent_prices[i-1]) / recent_prices[i-1])
        
        if len(returns) < 2:
            return None
        
        return statistics.stdev(returns)
    
    @staticmethod
    def calculate_volume_profile(volumes: List[float], period: int = 20) -> Dict[str, Any]:
        """Calculate volume profile metrics."""
        if len(volumes) < period:
            return {"avg_volume": 0, "volume_ratio": 0, "volume_trend": "NEUTRAL"}
        
        recent_volumes = volumes[-period:]
        avg_volume = sum(recent_volumes) / len(recent_volumes)
        current_volume = volumes[-1] if volumes else 0
        
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 0
        
        # Volume trend
        if len(recent_volumes) >= 5:
            first_half = sum(recent_volumes[:len(recent_volumes)//2]) / (len(recent_volumes)//2)
            second_half = sum(recent_volumes[len(recent_volumes)//2:]) / (len(recent_volumes) - len(recent_volumes)//2)
            
            if second_half > first_half * 1.1:
                volume_trend = "EXPANDING"
            elif second_half < first_half * 0.9:
                volume_trend = "CONTRACTING"
            else:
                volume_trend = "STABLE"
        else:
            volume_trend = "NEUTRAL"
        
        return {
            "avg_volume": avg_volume,
            "volume_ratio": volume_ratio,
            "volume_trend": volume_trend
        }
    
    @staticmethod
    def classify_funding(funding_rate: float) -> str:
        """Classify funding rate as positive/negative/extreme."""
        if funding_rate < -0.0005:
            return "NEGATIVE_EXTREME"
        elif funding_rate < 0:
            return "NEGATIVE"
        elif funding_rate > 0.0005:
            return "POSITIVE_EXTREME"
        elif funding_rate > 0:
            return "POSITIVE"
        else:
            return "NEUTRAL"
    
    @staticmethod
    def calculate_oi_change_percent(oi_series: List[Dict]) -> Optional[float]:
        """Calculate OI percentage change."""
        if len(oi_series) < 2:
            return None
        
        sorted_series = sorted(oi_series, key=lambda x: x["timestamp"])
        first_oi = sorted_series[0].get("oi", 0)
        last_oi = sorted_series[-1].get("oi", 0)
        
        if first_oi == 0:
            return None
        
        return ((last_oi - first_oi) / first_oi) * 100
    
    @staticmethod
    def calculate_oi_acceleration(oi_series: List[Dict]) -> Optional[float]:
        """Calculate OI acceleration (second derivative)."""
        if len(oi_series) < 3:
            return None
        
        sorted_series = sorted(oi_series, key=lambda x: x["timestamp"])
        oi_values = [entry.get("oi", 0) for entry in sorted_series]
        
        # First derivative (changes)
        changes = []
        for i in range(1, len(oi_values)):
            changes.append(oi_values[i] - oi_values[i-1])
        
        if len(changes) < 2:
            return None
        
        # Acceleration = change in changes
        acceleration = changes[-1] - changes[-2]
        return acceleration
    
    @staticmethod
    def detect_divergence(price_series: List[float], indicator_series: List[float]) -> str:
        """Detect divergence between price and indicator."""
        if len(price_series) < 5 or len(indicator_series) < 5:
            return "NONE"
        
        # Simple divergence detection
        price_recent = price_series[-5:]
        indicator_recent = indicator_series[-5:]
        
        price_trend = IndicatorsCalculator.calculate_price_trend(price_recent, 5)
        indicator_trend = IndicatorsCalculator.calculate_price_trend(indicator_recent, 5)
        
        if price_trend == "UP" and indicator_trend == "DOWN":
            return "NEGATIVE_DIVERGENCE"
        elif price_trend == "DOWN" and indicator_trend == "UP":
            return "POSITIVE_DIVERGENCE"
        else:
            return "NONE"