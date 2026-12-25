"""Detection engine for Short Recovering Scanner."""
from typing import Dict, Any, List, Optional
from backend.indicators.calculator import IndicatorsCalculator
import time

class DetectionEngine:
    """Rule-based detection engine for market patterns."""
    
    def __init__(self, collector):
        self.collector = collector
        self.indicators = IndicatorsCalculator()
    
    def detect_patterns(self, symbol: str) -> Dict[str, Any]:
        """Detect patterns for a given symbol."""
        # Get historical data
        spot_cvd_history = self.collector.get_recent_cvd(symbol, 24)
        oi_history = self.collector.get_recent_oi(symbol, 24)
        funding_history = self.collector.get_recent_funding(symbol, 24)
        
        # Get market snapshot
        snapshot = self.collector.get_latest_market_snapshot(symbol)
        
        result = {
            "symbol": symbol,
            "timestamp": time.time(),
            "patterns": [],
            "state": "INSUFFICIENT_DATA",
            "evidence": [],
            "contradictions": [],
            "missing": [],
            "invalidations": [],
            "data_quality": "UNKNOWN",
            "scores": {
                "short_covering": 0,
                "short_squeeze": 0
            }
        }
        
        # Check data quality
        data_quality = self._assess_data_quality(spot_cvd_history, oi_history, funding_history, snapshot)
        result["data_quality"] = data_quality
        
        if data_quality == "STALE" or data_quality == "UNAVAILABLE":
            result["state"] = "INSUFFICIENT_DATA"
            result["missing"].append("Insufficient historical data for analysis")
            return result
        
        # Calculate indicators
        spot_cvd_values = [entry.get("spot_cvd", 0) for entry in spot_cvd_history]
        oi_values = [entry.get("oi", 0) for entry in oi_history]
        
        # Detect patterns
        patterns = []
        evidence = []
        contradictions = []
        missing = []
        invalidations = []
        
        # Pattern A: Potential Short Covering
        short_covering_score, sc_evidence, sc_contradictions, sc_missing = self._detect_short_covering(
            symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values
        )
        if short_covering_score > 30:
            patterns.append("POTENTIAL_SHORT_COVERING")
            evidence.extend(sc_evidence)
            contradictions.extend(sc_contradictions)
            missing.extend(sc_missing)
        
        # Pattern B: Potential Short Squeeze
        short_squeeze_score, sq_evidence, sq_contradictions, sq_missing = self._detect_short_squeeze(
            symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values
        )
        if short_squeeze_score > 30:
            patterns.append("POTENTIAL_SHORT_SQUEEZE")
            evidence.extend(sq_evidence)
            contradictions.extend(sq_contradictions)
            missing.extend(sq_missing)
        
        # Pattern C: Spot-led Accumulation
        spot_acc_score, sa_evidence, sa_contradictions, sa_missing = self._detect_spot_accumulation(
            symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values
        )
        if spot_acc_score > 30:
            patterns.append("SPOT_LED_ACCUMULATION")
            evidence.extend(sa_evidence)
            contradictions.extend(sa_contradictions)
            missing.extend(sa_missing)
        
        # Pattern D: Derivatives-only Rally
        deriv_rally_score, dr_evidence, dr_contradictions, dr_missing = self._detect_derivatives_rally(
            symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values
        )
        if deriv_rally_score > 30:
            patterns.append("DERIVATIVES_ONLY_RALLY")
            evidence.extend(dr_evidence)
            contradictions.extend(dr_contradictions)
            missing.extend(dr_missing)
        
        # Pattern E: Short Squeeze Failure
        squeeze_failure_score, sf_evidence, sf_contradictions, sf_missing = self._detect_squeeze_failure(
            symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values
        )
        if squeeze_failure_score > 30:
            patterns.append("SHORT_SQUEEZE_FAILURE")
            evidence.extend(sf_evidence)
            contradictions.extend(sf_contradictions)
            missing.extend(sf_missing)
        
        # Pattern F: Liquidity-driven Recovery
        liquidity_recovery_score, lr_evidence, lr_contradictions, lr_missing = self._detect_liquidity_recovery(
            symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values
        )
        if liquidity_recovery_score > 30:
            patterns.append("LIQUIDITY_DRIVEN_RECOVERY")
            evidence.extend(lr_evidence)
            contradictions.extend(lr_contradictions)
            missing.extend(lr_missing)
        
        result["patterns"] = patterns
        result["evidence"] = list(set(evidence))
        result["contradictions"] = list(set(contradictions))
        result["missing"] = list(set(missing))
        
        # Determine state
        result["state"] = self._determine_state(patterns, short_covering_score, short_squeeze_score, data_quality)
        
        # Set scores
        result["scores"]["short_covering"] = round(short_covering_score, 1)
        result["scores"]["short_squeeze"] = round(short_squeeze_score, 1)
        
        return result
    
    def _assess_data_quality(self, spot_cvd_history, oi_history, funding_history, snapshot) -> str:
        """Assess data quality."""
        if not spot_cvd_history or len(spot_cvd_history) < 5:
            return "INSUFFICIENT"
        
        # Check staleness
        if spot_cvd_history:
            last_update = spot_cvd_history[-1].get("timestamp", 0)
            age = time.time() - last_update
            if age > 3600:  # older than 1 hour
                return "STALE"
        
        return "LIVE"
    
    def _detect_short_covering(self, symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values):
        """Detect potential short covering pattern."""
        score = 0
        evidence = []
        contradictions = []
        missing = []
        
        # Check OI change
        oi_change = self.indicators.calculate_oi_change_percent(oi_history)
        if oi_change is not None and oi_change < -1:  # OI decreasing
            score += 20
            evidence.append("Open Interest declining")
        
        # Check Futures CVD momentum (simulated - using spot CVD as proxy for now)
        cvd_momentum = self.indicators.calculate_cvd_momentum(spot_cvd_history, 10)
        if cvd_momentum is not None and cvd_momentum > 0:
            score += 20
            evidence.append("CVD momentum turning positive")
        
        # Check price recovery
        if snapshot:
            price_change = snapshot.get("price_change_24h", 0)
            if price_change > 0:
                score += 15
                evidence.append("Price moving upward")
        
        # Check spot CVD is neutral or declining
        if len(spot_cvd_values) >= 5:
            recent_spot_cvd = spot_cvd_values[-5:]
            trend = self.indicators.calculate_price_trend(recent_spot_cvd, 5)
            if trend in ["NEUTRAL", "DOWN"]:
                score += 15
                evidence.append("Spot CVD neutral or declining")
            else:
                contradictions.append("Spot CVD is positive - not confirming short covering")
        
        # Check volume
        if snapshot:
            volume = snapshot.get("volume", 0)
            if volume > 0:
                score += 10
                evidence.append("Volume present")
        
        # Missing data checks
        if not oi_history or len(oi_history) < 5:
            missing.append("Insufficient OI history")
        
        if not spot_cvd_history or len(spot_cvd_history) < 10:
            missing.append("Insufficient CVD history")
        
        # Penalty for contradictions
        penalty = len(contradictions) * 10
        score = max(0, score - penalty)
        
        return score, evidence, contradictions, missing
    
    def _detect_short_squeeze(self, symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values):
        """Detect potential short squeeze pattern."""
        score = 0
        evidence = []
        contradictions = []
        missing = []
        
        # Check funding rate
        if funding_history:
            last_funding = funding_history[-1].get("funding_rate", 0)
            funding_class = self.indicators.classify_funding(last_funding)
            if funding_class in ["NEGATIVE", "NEGATIVE_EXTREME"]:
                score += 25
                evidence.append(f"Negative funding rate ({funding_class})")
            elif funding_class == "POSITIVE_EXTREME":
                contradictions.append("Extreme positive funding - long crowding")
        
        # Check OI + price momentum
        oi_change = self.indicators.calculate_oi_change_percent(oi_history)
        if oi_change is not None and oi_change < -2:
            score += 20
            evidence.append("Significant OI decline")
        
        # Check CVD acceleration
        cvd_momentum = self.indicators.calculate_cvd_momentum(spot_cvd_history, 5)
        if cvd_momentum is not None and cvd_momentum > 0.05:
            score += 25
            evidence.append("Strong CVD acceleration")
        
        # Check price momentum
        if snapshot:
            price_change = snapshot.get("price_change_24h", 0)
            if price_change > 2:
                score += 15
                evidence.append("Strong price momentum")
        
        # Check volume expansion
        if snapshot:
            volume = snapshot.get("volume", 0)
            if volume > 0:
                score += 10
                evidence.append("Market participation increasing")
        
        # Missing data checks
        if not funding_history or len(funding_history) < 3:
            missing.append("Insufficient funding history")
        
        # Penalty for contradictions
        penalty = len(contradictions) * 15
        score = max(0, score - penalty)
        
        return score, evidence, contradictions, missing
    
    def _detect_spot_accumulation(self, symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values):
        """Detect spot-led accumulation pattern."""
        score = 0
        evidence = []
        contradictions = []
        missing = []
        
        # Check Spot CVD higher lows
        if len(spot_cvd_values) >= 10:
            recent_spot = spot_cvd_values[-10:]
            if self.indicators.detect_higher_lows(recent_spot):
                score += 25
                evidence.append("Spot CVD making higher lows")
            
            if self.indicators.detect_higher_highs(recent_spot):
                score += 20
                evidence.append("Spot CVD making higher highs")
        
        # Check spot CVD positive
        cvd_momentum = self.indicators.calculate_cvd_momentum(spot_cvd_history, 10)
        if cvd_momentum is not None and cvd_momentum > 0:
            score += 20
            evidence.append("Positive spot buying imbalance")
        
        # Check price stabilization
        if snapshot:
            price_change = snapshot.get("price_change_24h", 0)
            if abs(price_change) < 2:
                score += 15
                evidence.append("Price stabilization")
        
        # Check limited OI expansion
        oi_change = self.indicators.calculate_oi_change_percent(oi_history)
        if oi_change is not None and abs(oi_change) < 5:
            score += 15
            evidence.append("Limited OI expansion")
        
        # Missing data
        if not spot_cvd_history or len(spot_cvd_history) < 10:
            missing.append("Insufficient Spot CVD history")
        
        # Penalty
        penalty = len(contradictions) * 10
        score = max(0, score - penalty)
        
        return score, evidence, contradictions, missing
    
    def _detect_derivatives_rally(self, symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values):
        """Detect derivatives-only rally pattern."""
        score = 0
        evidence = []
        contradictions = []
        missing = []
        
        # Strong futures CVD (we're using spot CVD as proxy)
        cvd_momentum = self.indicators.calculate_cvd_momentum(spot_cvd_history, 10)
        if cvd_momentum is not None and cvd_momentum > 0.1:
            score += 25
            evidence.append("Strong CVD momentum")
        
        # OI expanding
        oi_change = self.indicators.calculate_oi_change_percent(oi_history)
        if oi_change is not None and oi_change > 5:
            score += 25
            evidence.append("Open Interest expanding")
        
        # Price increasing
        if snapshot:
            price_change = snapshot.get("price_change_24h", 0)
            if price_change > 2:
                score += 20
                evidence.append("Price increasing")
        
        # Spot CVD weak or negative
        if len(spot_cvd_values) >= 5:
            recent_spot = spot_cvd_values[-5:]
            trend = self.indicators.calculate_price_trend(recent_spot, 5)
            if trend in ["NEUTRAL", "DOWN"]:
                score += 20
                evidence.append("Spot CVD weak or negative")
            else:
                contradictions.append("Spot CVD is positive - contradicting derivatives rally")
        
        # Missing
        if not oi_history or len(oi_history) < 5:
            missing.append("Insufficient OI history")
        
        # Penalty
        penalty = len(contradictions) * 15
        score = max(0, score - penalty)
        
        return score, evidence, contradictions, missing
    
    def _detect_squeeze_failure(self, symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values):
        """Detect short squeeze failure pattern."""
        score = 0
        evidence = []
        contradictions = []
        missing = []
        
        # Initial breakout (price up)
        if snapshot:
            price_change = snapshot.get("price_change_24h", 0)
            if price_change > 0:
                score += 15
                evidence.append("Initial upward breakout")
        
        # CVD weakening
        cvd_momentum = self.indicators.calculate_cvd_momentum(spot_cvd_history, 5)
        if cvd_momentum is not None and cvd_momentum < 0:
            score += 25
            evidence.append("CVD momentum weakening")
        
        # Spot CVD failing
        if len(spot_cvd_values) >= 5:
            recent_spot = spot_cvd_values[-5:]
            trend = self.indicators.calculate_price_trend(recent_spot, 5)
            if trend in ["NEUTRAL", "DOWN"]:
                score += 20
                evidence.append("Spot CVD failing to confirm")
        
        # OI rebuilding
        oi_change = self.indicators.calculate_oi_change_percent(oi_history)
        if oi_change is not None and oi_change > 0:
            score += 20
            evidence.append("OI rebuilding against price")
        
        # Missing
        if not oi_history or len(oi_history) < 5:
            missing.append("Insufficient OI history")
        
        # Penalty
        penalty = len(contradictions) * 10
        score = max(0, score - penalty)
        
        return score, evidence, contradictions, missing
    
    def _detect_liquidity_recovery(self, symbol, spot_cvd_history, oi_history, funding_history, snapshot, spot_cvd_values, oi_values):
        """Detect liquidity-driven recovery pattern."""
        score = 0
        evidence = []
        contradictions = []
        missing = []
        
        # Price sweeps low then recovers (simplified)
        if snapshot:
            price_change = snapshot.get("price_change_24h", 0)
            if price_change > -1 and price_change < 1:
                score += 15
                evidence.append("Price near recent low")
        
        # OI declines significantly
        oi_change = self.indicators.calculate_oi_change_percent(oi_history)
        if oi_change is not None and oi_change < -3:
            score += 25
            evidence.append("Significant OI decline")
        
        # CVD reverses
        cvd_momentum = self.indicators.calculate_cvd_momentum(spot_cvd_history, 5)
        if cvd_momentum is not None and cvd_momentum > 0:
            score += 25
            evidence.append("CVD momentum reversing")
        
        # Spot CVD recovering
        if len(spot_cvd_values) >= 5:
            recent_spot = spot_cvd_values[-5:]
            trend = self.indicators.calculate_price_trend(recent_spot, 5)
            if trend == "UP":
                score += 20
                evidence.append("Spot CVD recovering")
        
        # Missing
        if not oi_history or len(oi_history) < 5:
            missing.append("Insufficient OI history")
        
        # Penalty
        penalty = len(contradictions) * 10
        score = max(0, score - penalty)
        
        return score, evidence, contradictions, missing
    
    def _determine_state(self, patterns, short_covering_score, short_squeeze_score, data_quality) -> str:
        """Determine the current market state based on patterns and scores."""
        if data_quality in ["INSUFFICIENT", "STALE", "UNAVAILABLE"]:
            return "INSUFFICIENT_DATA"
        
        if "SHORT_SQUEEZE_FAILURE" in patterns:
            return "FAILED_SIGNAL"
        
        if short_squeeze_score >= 75:
            return "CONFIRMED_SHORT_SQUEEZE"
        elif short_squeeze_score >= 50:
            return "POTENTIAL_SHORT_SQUEEZE"
        
        if short_covering_score >= 75:
            return "CONFIRMED_SHORT_COVERING"
        elif short_covering_score >= 50:
            return "POTENTIAL_SHORT_COVERING"
        
        if short_covering_score >= 30 or short_squeeze_score >= 30:
            return "EARLY_DEVELOPING"
        
        return "WATCHING"