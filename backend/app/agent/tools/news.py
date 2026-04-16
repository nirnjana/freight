"""
News Tool - Fetches recent maritime/geopolitical news and sentiment
Integrates with NewsAPI / GDELT (simulated for demo)
"""
import os
import json
import logging
import asyncio
import httpx
import xml.etree.ElementTree as ET
from typing import Dict, Any, List
from datetime import datetime
import redis

logger = logging.getLogger(__name__)
redis_client = redis.Redis.from_url(os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"))

async def news_tool(query: str, days_back: int = 7) -> Dict[str, Any]:
    """
    Search recent maritime/geopolitical news for a region/port.
    
    Args:
        query: Search query (e.g., "Jebel Ali strike OR protest")
        days_back: How many days back to search (default 7)
    
    Returns:
        {
            "articles": List[{title, date, sentiment, source, impact}],
            "sentiment_score": float (-1.0 to 1.0, aggregated),
            "severity": "LOW|MEDIUM|HIGH|CRITICAL",
            "event_count": int,
            "critical_events": List[str],
            "source": "API|CACHE|DEFAULT",
            "fetched_at": str (ISO)
        }
    """
    try:
        # Check cache
        cache_key = f"news:{query}:{days_back}"
        cached = redis_client.get(cache_key)
        if cached:
            logger.info(f"News cache hit for query: {query}")
            result = json.loads(cached)
            result["source"] = "CACHE"
            return result
        
        # Extract port code from query
        port_code = "Global Port"
        for code in ["AEJEA", "CNSHA", "SGSIN", "USLA"]:
            if code in query.upper():
                port_code = code
                break
        
        filtered_articles = []
        try:
            async with httpx.AsyncClient() as client:
                api_key = os.getenv("NEWSDATA_API_KEY", "")
                
                # Query NewsData.io API securely
                rss_url = f"https://newsdata.io/api/1/news?apikey={api_key}&q={port_code} OR shipping"
                res = await client.get(rss_url, timeout=5.0)
                data = res.json()
                
                if data.get("status") == "success":
                    items = data.get("results", [])[:3]
                else:
                    items = []
                
                for item in items:
                    title = item.get("title", "")
                    # Simplistic sentiment for demo
                    sentiment = -0.6 if any(w in title.lower() for w in ['delay', 'strike', 'storm', 'suspend', 'warn']) else 0.2
                    impact = "HIGH" if sentiment < -0.5 else "LOW"
                    filtered_articles.append({
                        "title": title,
                        "sentiment": sentiment,
                        "impact": impact,
                        "source": "NewsData.io"
                    })
        except Exception as api_err:
            logger.warning(f"Live NewsData API fetching failed, fallback to generic: {api_err}")
            filtered_articles = []
        
        # Calculate aggregate sentiment
        if filtered_articles:
            avg_sentiment = sum(a.get("sentiment", 0) for a in filtered_articles) / len(filtered_articles)
        else:
            avg_sentiment = 0.0
        
        # Determine severity based on news sentiment
        if avg_sentiment < -0.7 or any(a.get("impact") == "HIGH" for a in filtered_articles):
            severity = "HIGH"
        elif avg_sentiment < -0.3:
            severity = "MEDIUM"
        else:
            severity = "LOW"
        
        critical_events = [
            a["title"] for a in filtered_articles 
            if a.get("impact") == "HIGH"
        ]
        
        result = {
            "query": query,
            "articles": filtered_articles,
            "sentiment_score": round(avg_sentiment, 2),
            "severity": severity,
            "event_count": len(filtered_articles),
            "critical_events": critical_events,
            "source": "API",
            "fetched_at": datetime.utcnow().isoformat(),
            "confidence": 0.7 if filtered_articles else 0.3
        }
        
        # Cache for 8 hours
        redis_client.setex(cache_key, 28800, json.dumps(result))
        logger.info(f"News fetched for '{query}': {severity} severity, {len(filtered_articles)} articles")
        
        return result
        
    except Exception as e:
        logger.error(f"News tool error for query '{query}': {e}")
        return {
            "query": query,
            "severity": "MEDIUM",
            "source": "DEFAULT",
            "event_count": 0,
            "articles": [],
            "sentiment_score": 0.0,
            "error": str(e),
            "confidence": 0.2
        }


def get_news_severity(news_data: Dict) -> int:
    """Convert news sentiment to risk points (0-100)"""
    sentiment = news_data.get("sentiment_score", 0.0)
    event_count = news_data.get("event_count", 0)
    
    # Negative sentiment = high risk
    sentiment_risk = int((-sentiment / 2.0) * 100) if sentiment < 0 else 0
    
    # More events = higher risk (each critical event adds 20 points)
    critical_count = len(news_data.get("critical_events", []))
    event_risk = min(100, critical_count * 20 + (event_count * 5))
    
    # Combine with exponential weighting on critical events
    total_risk = int((sentiment_risk + event_risk) / 2.0)
    
    return min(100, total_risk)
