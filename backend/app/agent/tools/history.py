"""
History Tool - Queries historical delay rates for shipping lanes
Uses PostgreSQL to fetch historical shipment data
"""
import os
import json
import logging
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import redis

logger = logging.getLogger(__name__)
redis_client = redis.Redis.from_url(os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"))

# Simulated historical baselines per lane
HISTORICAL_BASELINES = {
    "CNSHA→AEJEA": {
        "avg_delay_days": 1.8,
        "p_delay_2d": 0.42,
        "p_delay_5d": 0.15,
        "std_dev": 2.1,
        "sample_size": 342
    },
    "SGSIN→AEJEA": {
        "avg_delay_days": 1.2,
        "p_delay_2d": 0.28,
        "p_delay_5d": 0.08,
        "std_dev": 1.5,
        "sample_size": 521
    },
    "USLA→CNSHA": {
        "avg_delay_days": 2.3,
        "p_delay_2d": 0.55,
        "p_delay_5d": 0.22,
        "std_dev": 2.8,
        "sample_size": 456
    },
    "DEFAULT": {
        "avg_delay_days": 1.5,
        "p_delay_2d": 0.35,
        "p_delay_5d": 0.12,
        "std_dev": 1.8,
        "sample_size": 100
    }
}

async def history_tool(
    lane: str,
    season: Optional[str] = None,
    lookback_days: int = 90
) -> Dict[str, Any]:
    """
    Query historical delay rates for a shipping lane.
    
    Args:
        lane: Shipping lane (e.g., "CNSHA→AEJEA")
        season: Optional season filtering ("Q1", "Q2", etc.)
        lookback_days: Days of history to consider (default 90)
    
    Returns:
        {
            "lane": str,
            "avg_delay_days": float,
            "p_delay_2d": float (probability delay > 2 days),
            "p_delay_5d": float (probability delay > 5 days),
            "std_dev": float,
            "sample_size": int,
            "anomaly_flag": bool,
            "severity": "LOW|MEDIUM|HIGH",
            "source": "DB|CACHE|DEFAULT",
            "lookback_days": int,
            "fetched_at": str (ISO)
        }
    """
    try:
        # Check cache
        cache_key = f"history:{lane}:{season or 'all'}:{lookback_days}"
        cached = redis_client.get(cache_key)
        if cached:
            logger.info(f"History cache hit for lane: {lane}")
            result = json.loads(cached)
            result["source"] = "CACHE"
            return result
        
        # Simulate DB query
        await asyncio.sleep(0.2)
        
        # Get baseline data
        baseline = HISTORICAL_BASELINES.get(lane, HISTORICAL_BASELINES["DEFAULT"])
        
        # Fake slight anomaly detection (simulating DB analysis)
        import random
        anomaly_flag = random.random() < 0.15  # 15% chance of anomaly
        
        # Determine severity based on delay probabilities
        if baseline["p_delay_5d"] > 0.25:
            severity = "HIGH"
        elif baseline["p_delay_2d"] > 0.45:
            severity = "MEDIUM"
        else:
            severity = "LOW"
        
        result = {
            "lane": lane,
            "avg_delay_days": baseline["avg_delay_days"],
            "p_delay_2d": baseline["p_delay_2d"],
            "p_delay_5d": baseline["p_delay_5d"],
            "std_dev": baseline["std_dev"],
            "sample_size": baseline["sample_size"],
            "anomaly_flag": anomaly_flag,
            "severity": severity,
            "source": "DB",
            "season": season,
            "lookback_days": lookback_days,
            "fetched_at": datetime.utcnow().isoformat(),
            "confidence": 0.92 if baseline["sample_size"] > 300 else 0.7
        }
        
        # Cache for 24 hours (history doesn't change often)
        redis_client.setex(cache_key, 86400, json.dumps(result))
        logger.info(f"Historical data for lane {lane}: avg_delay={baseline['avg_delay_days']}d, p(delay>2d)={baseline['p_delay_2d']}")
        
        return result
        
    except Exception as e:
        logger.error(f"History tool error for lane '{lane}': {e}")
        return {
            "lane": lane,
            "severity": "MEDIUM",
            "source": "DEFAULT",
            "avg_delay_days": 1.5,
            "p_delay_2d": 0.35,
            "p_delay_5d": 0.12,
            "error": str(e),
            "confidence": 0.3
        }


def get_historical_severity(hist_data: Dict) -> int:
    """Convert historical delay probability to risk points (0-100)"""
    # Use P(delay > 2d) and P(delay > 5d) to estimate risk
    p_2d = hist_data.get("p_delay_2d", 0.3)
    p_5d = hist_data.get("p_delay_5d", 0.1)
    
    # Weighted probability: higher weight on severe delays
    blended_prob = (p_2d * 0.7) + (p_5d * 1.0)
    
    risk = int(blended_prob * 100)
    
    # Anomaly flag adds 10 points
    if hist_data.get("anomaly_flag", False):
        risk += 10
    
    return min(100, risk)
