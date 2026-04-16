"""
Risk Scorer - Computes composite risk score using Bayesian fusion
Provides SHAP value extraction for explainability
Uses XGBoost for delay probability estimation
"""
import json
import logging
import pickle
import os
from typing import Dict, List, Any, Tuple
from datetime import datetime
import numpy as np

logger = logging.getLogger(__name__)

# Simulated XGBoost model weights (would be loaded from trained model in production)
class SimulatedXGBoost:
    """Lightweight ML model simulator for hackathon demo"""
    
    FEATURE_WEIGHTS = {
        "port_queue_depth": 0.31,
        "port_queue_percentile": 0.28,
        "berth_availability": -0.15,
        "wind_kts": 0.15,
        "visibility_km": -0.12,
        "weather_advisory_binary": 0.18,
        "news_sentiment_score": 0.14,
        "news_event_count_7d": 0.08,
        "lane_avg_delay_days": 0.18,
        "lane_p_delay_2d": 0.22,
        "vessel_reliability_score": -0.10,
        "days_to_eta": 0.05,
        "cargo_sensitivity_score": 0.08,
        "season_index": 0.06,
        "composite_risk_raw": 0.25,
        "signals_available_count": -0.05
    }
    
    BASE_DELAY = 1.5  # Base delay expectation in days
    BASE_PROBABILITY = 0.45  # Base delay probability
    
    def predict_delay_days(self, features: Dict[str, float]) -> float:
        """Predict expected delay in days"""
        weighted_sum = self.BASE_DELAY
        for feature_name, weight in self.FEATURE_WEIGHTS.items():
            if feature_name in features:
                value = features[feature_name]
                # Normalize features to 0-1 range for combining
                normalized_value = max(0, min(1, value / 100.0))
                weighted_sum += weight * normalized_value * 100
        
        # Clip to reasonable range
        return max(0, min(10, weighted_sum / 100.0 * 5))
    
    def predict_probability(self, features: Dict[str, float]) -> float:
        """Predict probability of delay > 2 days (0-1)"""
        import numpy as np
        delay_days = self.predict_delay_days(features)
        
        # Sigmoid curve: logistic transformation
        # High delays → high probability
        x = (delay_days - 2.0) * 0.8  # Shift and scale
        probability = 1.0 / (1.0 + np.exp(-x))
        
        return float(probability)
    
    def get_shap_values(self, features: Dict[str, float], prediction: float) -> List[Dict[str, Any]]:
        """
        Approximate SHAP values for feature attribution.
        Returns list of {feature, contribution, value}
        """
        shap_values = []
        
        for feature_name, weight in sorted(self.FEATURE_WEIGHTS.items(), key=lambda x: abs(x[1]), reverse=True):
            if feature_name in features:
                value = features[feature_name]
                # Contribution = weight * (normalized value - baseline)
                normalized_value = max(0, min(1, value / 100.0))
                baseline = 0.5  # Assume baseline is 50th percentile
                
                contribution = weight * (normalized_value - baseline) * 100
                
                shap_values.append({
                    "feature": feature_name,
                    "contribution": round(contribution, 2),
                    "value": round(value, 2),
                    "weight": round(weight, 3)
                })
        
        return sorted(shap_values, key=lambda x: abs(x["contribution"]), reverse=True)


def compute_signal_severity_score(signal_data: Dict[str, Any]) -> int:
    """
    Convert a signal's severity to a 0-100 risk score.
    Severity mapping: LOW=20, MEDIUM=50, HIGH=80, CRITICAL=95
    """
    severity = signal_data.get("severity", "MEDIUM")
    SEVERITY_MAP = {
        "LOW": 20,
        "MEDIUM": 50,
        "HIGH": 80,
        "CRITICAL": 95
    }
    return SEVERITY_MAP.get(severity, 50)


def compute_composite_risk_score(signals: Dict[str, Any]) -> int:
    """
    Compute weighted Bayesian fusion of signal severities.
    
    Formula:
    - Normalize each signal to severity score (0-100)
    - Apply signal weights
    - Blend with nonlinear boost at high end
    
    Args:
        signals: Dict with keys like "weather", "port", "news", "history"
                Each has a "severity" field
    
    Returns:
        Composite risk score (0-100)
    """
    # Signal weights (should sum to ~1.0)
    SIGNAL_WEIGHTS = {
        "port_congestion": 0.31,
        "weather": 0.28,
        "news_sentiment": 0.14,
        "historical_baseline": 0.18,
        "customs": 0.09
    }
    
    weighted_sum = 0.0
    weight_total = 0.0
    valid_signals = 0
    
    for signal_name, weight in SIGNAL_WEIGHTS.items():
        if signal_name in signals:
            signal = signals[signal_name]
            severity_score = compute_signal_severity_score(signal)
            weighted_sum += severity_score * weight
            weight_total += weight
            valid_signals += 1
            logger.debug(f"Signal {signal_name}: {signal.get('severity')} -> {severity_score} pts")
    
    # Normalize
    if weight_total > 0:
        composite = weighted_sum / weight_total
    else:
        composite = 50.0  # Default to MEDIUM if no signals
    
    # Apply nonlinear boost at high end (risk compounds)
    if composite > 50:
        boost = ((composite - 50) / 50) ** 1.3 * 20  # Exponential boost
        composite = min(100, composite + boost)
    
    return int(composite)


def compute_risk_metrics(
    signals: Dict[str, Any],
    shipment_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Full risk computation pipeline.
    
    Returns:
        {
            "risk_score": int (0-100),
            "delay_probability": float (0-1),
            "expected_delay_days": float,
            "confidence_interval": (float, float),
            "risk_factors": List[Dict],
            "model_version": str
        }
    """
    logger.info("Computing risk metrics...")
    
    # Step 1: Compute composite risk score from signals
    risk_score = compute_composite_risk_score(signals)
    
    # Step 2: Build feature vector for ML model
    features = _build_feature_vector(signals, shipment_data)
    
    # Step 3: Run ML model inference
    model = SimulatedXGBoost()
    delay_probability = model.predict_probability(features)
    expected_delay_days = model.predict_delay_days(features)
    shap_values = model.get_shap_values(features, risk_score)
    
    # Step 4: Compute confidence interval
    # Wider interval if fewer signals available
    signals_available = len([s for s in signals.values() if s.get("source") != "DEFAULT"])
    confidence_width = max(1.0, 3.0 - (signals_available * 0.5))
    
    lower_bound = max(0, expected_delay_days - confidence_width)
    upper_bound = expected_delay_days + confidence_width
    
    # Step 5: Build risk factors from SHAP
    risk_factors = _build_risk_factors(shap_values)
    
    result = {
        "risk_score": risk_score,
        "delay_probability": round(delay_probability, 2),
        "expected_delay_days": round(expected_delay_days, 2),
        "confidence_interval": [round(lower_bound, 1), round(upper_bound, 1)],
        "risk_factors": risk_factors,
        "signals_used": list(signals.keys()),
        "model_version": "xgb_v1_simulated",
        "computation_timestamp": datetime.utcnow().isoformat()
    }
    
    logger.info(f"Risk score: {risk_score}, Delay prob: {delay_probability}, Expected delay: {expected_delay_days}d")
    
    return result


def _build_feature_vector(signals: Dict[str, Any], shipment_data: Dict[str, Any]) -> Dict[str, float]:
    """Convert signals + shipment data into ML feature vector"""
    features = {}
    
    # Port features
    if "port_congestion" in signals:
        port = signals["port_congestion"]
        features["port_queue_depth"] = port.get("queue_vessels", 30) * 2  # Scale to 0-100
        features["port_queue_percentile"] = port.get("queue_percentile", 50)
        features["berth_availability"] = port.get("berth_availability", 0.5) * 100
    
    # Weather features
    if "weather" in signals:
        weather = signals["weather"]
        features["wind_kts"] = min(100, weather.get("wind_kts", 15))
        features["visibility_km"] = min(100, weather.get("visibility_km", 10) * 10)
        features["weather_advisory_binary"] = 80 if weather.get("advisory") else 20
    
    # News features
    if "news_sentiment" in signals:
        news = signals["news_sentiment"]
        features["news_sentiment_score"] = (1.0 + news.get("sentiment_score", 0.0)) / 2.0 * 100
        features["news_event_count_7d"] = news.get("event_count", 0) * 10
    
    # Historical features
    if "historical_baseline" in signals:
        hist = signals["historical_baseline"]
        features["lane_avg_delay_days"] = hist.get("avg_delay_days", 1.5) * 50
        features["lane_p_delay_2d"] = hist.get("p_delay_2d", 0.3) * 100
        features["vessel_reliability_score"] = 70  # Assume mid-range
    
    # Contextual features
    features["days_to_eta"] = shipment_data.get("days_to_eta", 5) * 10
    features["cargo_sensitivity_score"] = _get_cargo_sensitivity(shipment_data.get("cargo_type", "general")) * 100
    features["season_index"] = shipment_data.get("season_index", 2.5) * 20
    
    # Derived features
    features["composite_risk_raw"] = compute_composite_risk_score(signals)
    features["signals_available_count"] = len([s for s in signals.values() if s.get("source") != "DEFAULT"]) * 20
    
    return features


def _build_risk_factors(shap_values: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Convert SHAP values to user-friendly risk factors.
    Top 5-7 factors with human-readable descriptions.
    """
    risk_factors = []
    
    for shap in shap_values[:6]:  # Top 6
        factor_name = shap["feature"].replace("_", " ").title()
        contribution = shap["contribution"]
        
        # Only include factors that significantly contribute (|contribution| > 2%)
        if abs(contribution) > 2:
            risk_factors.append({
                "factor": factor_name,
                "contribution": round(contribution, 1),
                "value": shap["value"],
                "direction": "increases" if contribution > 0 else "decreases"
            })
    
    return risk_factors


def _get_cargo_sensitivity(cargo_type: str) -> float:
    """
    Get cargo sensitivity factor (0-1).
    Some cargo types are more sensitive to delays.
    """
    sensitivity_map = {
        "perishable": 0.95,
        "pharmaceutical": 0.90,
        "electronics": 0.60,
        "machinery": 0.40,
        "bulk": 0.20,
        "general": 0.50
    }
    
    return sensitivity_map.get(cargo_type.lower(), 0.50)
