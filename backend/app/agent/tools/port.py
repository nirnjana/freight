"""
Port Congestion Tool - Fetches current port queue depth and berth availability
Simulates MarineTraffic data integration
"""
import os
import json
import logging
import asyncio
from typing import Dict, Any
from datetime import datetime
import redis

logger = logging.getLogger(__name__)
redis_client = redis.Redis.from_url(os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"))

# Simulated port congestion baseline (30-day average)
PORT_BASELINES = {
    "AEJEA": {"baseline_queue": 35, "baseline_wait_days": 3.2, "trend": "up"},
    "CNSHA": {"baseline_queue": 28, "baseline_wait_days": 2.1, "trend": "stable"},
    "SGSIN": {"baseline_queue": 42, "baseline_wait_days": 3.8, "trend": "down"},
    "USLA": {"baseline_queue": 20, "baseline_wait_days": 1.5, "trend": "stable"},
}

async def port_tool(port_code: str) -> Dict[str, Any]:
    """
    Get current port congestion, queue depth, berth availability.
    
    Args:
        port_code: UN/LOCODE (e.g., "AEJEA")
    
    Returns:
        {
            "port": str,
            "queue_vessels": int,
            "avg_wait_days": float,
            "berth_availability": float (0-1),
            "trend": "up|down|stable",
            "severity": "LOW|MEDIUM|HIGH|CRITICAL",
            "queue_percentile": float,
            "source": "API|CACHE|DEFAULT",
            "fetched_at": str (ISO)
        }
    """
    try:
        # Check cache
        cache_key = f"port:{port_code}"
        cached = redis_client.get(cache_key)
        if cached:
            logger.info(f"Port cache hit for {port_code}")
            result = json.loads(cached)
            result["source"] = "CACHE"
            return result
        
        # Simulate API call
        await asyncio.sleep(0.3)
        
        baseline = PORT_BASELINES.get(port_code, {"baseline_queue": 30, "baseline_wait_days": 3.0, "trend": "stable"})
        
        # Simulate current state (can vary by ±40% from baseline)
        import random
        variation = random.uniform(0.7, 1.4)
        current_queue = int(baseline["baseline_queue"] * variation)
        current_wait = baseline["baseline_wait_days"] * variation
        
        # Determine severity
        percentile = (current_queue / 50.0) * 100  # Normalized against 50-vessel capacity
        if percentile > 80:
            severity = "CRITICAL"
        elif percentile > 60:
            severity = "HIGH"
        elif percentile > 40:
            severity = "MEDIUM"
        else:
            severity = "LOW"
        
        result = {
            "port": port_code,
            "queue_vessels": current_queue,
            "avg_wait_days": round(current_wait, 1),
            "berth_availability": max(0.0, 1.0 - (percentile / 100.0)),
            "trend": baseline["trend"],
            "severity": severity,
            "queue_percentile": round(percentile, 1),
            "baseline_queue": baseline["baseline_queue"],
            "source": "API",
            "fetched_at": datetime.utcnow().isoformat(),
            "confidence": 0.85
        }
        
        # Cache for 4 hours
        redis_client.setex(cache_key, 14400, json.dumps(result))
        logger.info(f"Port congestion for {port_code}: {result['severity']} ({current_queue} vessels)")
        
        return result
        
    except Exception as e:
        logger.error(f"Port tool error for {port_code}: {e}")
        return {
            "port": port_code,
            "severity": "MEDIUM",
            "source": "DEFAULT",
            "error": str(e),
            "confidence": 0.3
        }


def get_queue_severity(port_data: Dict) -> int:
    """Convert port queue to risk points (0-100)"""
    percentile = port_data.get("queue_percentile", 50)
    # Nonlinear scaling: high queue depth increases risk exponentially
    risk = int((percentile / 100.0) ** 1.5 * 100)
    return min(100, risk)
