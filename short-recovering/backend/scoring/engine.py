"""Scoring engine for Short Recovering Scanner."""
from typing import Dict, Any, Optional
from backend.detection.engine import DetectionEngine

class ScoringEngine:
    """Calculate Smart Money scores for short covering and short squeeze."""
    
    def __init__(self, collector):
        self.collector = collector
        self.detection_engine = DetectionEngine(collector)
    
    def calculate_scores(self, symbol: str) -> Dict[str, Any]:
        """Calculate both short covering and short squeeze scores."""
        detection_result = self.detection_engine.detect_patterns(symbol)
        
        scores = {
            "symbol": symbol,
            "timestamp": detection_result["timestamp"],
            "short_covering_score": detection_result["scores"]["short_covering"],
            "short_squeeze_score": detection_result["scores"]["short_squeeze"],
            "state": detection_result["state"],
            "data_quality": detection_result["data_quality"],
            "patterns": detection_result["patterns"],
            "evidence": detection_result["evidence"],
            "contradictions": detection_result["contradictions"],
            "missing": detection_result["missing"],
            "breakdown": {
                "short_covering": self._get_score_breakdown(detection_result, "short_covering"),
                "short_squeeze": self._get_score_breakdown(detection_result, "short_squeeze")
            }
        }
        
        return scores
    
    def _get_score_breakdown(self, detection_result, score_type) -> Dict[str, Any]:
        """Get detailed score breakdown."""
        score = detection_result["scores"][score_type]
        
        # Classify score
        if score < 40:
            classification = "Weak"
        elif score < 60:
            classification = "Developing"
        elif score < 75:
            classification = "Potential"
        elif score < 90:
            classification = "High-quality candidate"
        else:
            classification = "Strong multi-factor confirmation"
        
        return {
            "score": score,
            "classification": classification,
            "evidence": detection_result["evidence"],
            "contradictions": detection_result["contradictions"],
            "missing": detection_result["missing"]
        }