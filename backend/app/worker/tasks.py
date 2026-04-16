import time
import os
import redis
import json
import logging
import asyncio
from .celery_app import celery_app

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

logger = logging.getLogger(__name__)

redis_client = redis.Redis.from_url(
    os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
)

@celery_app.task(bind=True, name="process_shipment_risk")
def process_shipment_risk(self, shipment_id: str, idempotency_key: str):
    logger.info(f"Worker received task for shipment {shipment_id}")

    # --- IDEMPOTENCY CHECK ---
    cache_key = f"task_idempotency:{idempotency_key}"
    if redis_client.get(cache_key):
        logger.info("Idempotency hit! Returning cached result.")
        return json.loads(redis_client.get(cache_key))

    # --- IMPORTS (safe inside Celery) ---
    from app.agent.orchestrator import FreightAgent
    from app.agent.tools.weather import weather_tool
    from app.agent.tools.port import port_tool
    from app.agent.tools.news import news_tool
    from app.agent.tools.history import history_tool
    from app.agent.mitigation import get_recommendations

    # --- RUN AGENT ---
    logger.info("Running FreightAgent...")

    agent = FreightAgent(
        tools={
            "weather": weather_tool,
            "port": port_tool,
            "news": news_tool,
            "history": history_tool
        }
    )

    shipment_data = {
        "port": "Jebel Ali",
        "lane": "CNSHA→AEJEA"
    }

    # SAFE ASYNC EXECUTION
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    result = loop.run_until_complete(agent.run(shipment_data))
    loop.close()

    risk_score = result["risk_score"]
    signals = result["signals"]
    trace = result["trace"]

    # MITIGATION (DECISION ENGINE)
    recommendations = get_recommendations(risk_score)

    # --- BUILD REALISTIC RISK FACTORS ---
    risk_factors = []
    for key, val in signals.items():
        contribution = 30 if val.get("severity") == "HIGH" else 15
        risk_factors.append({
            "factor": key,
            "contribution": contribution,
            "value": str(val)
        })

    # --- LLM EXPLANATION ---
    llm_narrative = "Standard delay."
    openai_key = os.getenv("OPENAI_API_KEY")

    if openai_key and OpenAI:
        try:
            client = OpenAI(api_key=openai_key)
            prompt = f"Explain this shipment risk in 2 sentences.\nRisk Score: {risk_score}\nFactors: {json.dumps(risk_factors)}"
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a logistics AI assistant."},
                    {"role": "user", "content": prompt}
                ]
            )
            llm_narrative = response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI call failed: {e}")

    # --- FINAL RESULT ---
    final_result = {
        "shipment_id": shipment_id,
        "risk_score": risk_score,
        "delay_probability": round(risk_score / 100.0, 2),
        "expected_delay_days": round(risk_score / 25.0, 1),
        "confidence_interval": [1.5, 5.0],
        "risk_factors": risk_factors,
        "llm_narrative": llm_narrative,
        "recommendations": recommendations,
        "agent_trace": trace,
        "status": "COMPLETED"
    }

    # --- SAVE FOR IDEMPOTENCY ---
    redis_client.setex(cache_key, 86400, json.dumps(final_result))
    logger.info("Task completed successfully.")
    return final_result
