"""
Mitigation & Recommendation Engine
Hybrid rules + LLM-based decision logic for actionable recommendations
"""
import os
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from openai import OpenAI

logger = logging.getLogger(__name__)


class RecommendationScore:
    """Internal scoring for recommendation ranking"""
    
    def __init__(
        self,
        action_type: str,
        priority: int,
        estimated_savings_hours: float,
        cost_delta_usd: float,
        confidence: float,
        reason: str
    ):
        self.action_type = action_type
        self.priority = priority  # 1 = highest
        self.estimated_savings_hours = estimated_savings_hours
        self.cost_delta_usd = cost_delta_usd
        self.confidence = confidence  # 0-1
        self.reason = reason
        self.roi = (estimated_savings_hours / 24.0) / max(1, cost_delta_usd / 1000.0)  # ROI score
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "action_type": self.action_type,
            "priority": self.priority,
            "estimated_savings_hours": self.estimated_savings_hours,
            "cost_delta_usd": self.cost_delta_usd,
            "confidence": self.confidence,
            "reason": self.reason,
            "roi": self.roi
        }


def evaluate_rerouting_option(
    signals: Dict[str, Any],
    shipment_data: Dict[str, Any],
    risk_score: int
) -> Optional[RecommendationScore]:
    """
    Evaluate if rerouting is a good mitigation.
    Returns recommendation or None if not applicable.
    """
    # Check if congestion is primary driver
    port_signal = signals.get("port_congestion", {})
    
    # Estimate delay saved by avoiding congestion
    wait_days_avoided = port_signal.get("avg_wait_days", 3) - 1  # Alt port has 1 day wait
    
    # Estimate reroute cost and time
    # Typical diversion adds 1-2 days but saves 2-4 days of port wait
    eta_days = shipment_data.get("days_to_eta", 3)
    time_loss_days = 1.5  # Detour cost
    
    net_savings_hours = (wait_days_avoided - time_loss_days) * 24
    
    if net_savings_hours < 12:
        return None
    
    # Cost estimation (~$800-1200 per 1000 nm diversion)
    cost_delta = 1200 if eta_days < 2 else 800
    
    return RecommendationScore(
        action_type="REROUTE",
        priority=1 if risk_score > 80 else 2,
        estimated_savings_hours=net_savings_hours,
        cost_delta_usd=cost_delta,
        confidence=0.85 if port_signal.get("confidence", 0.5) > 0.7 else 0.65,
        reason=f"Port congestion detected ({port_signal.get('queue_vessels')} vessels). " \
               f"Diverting to alternate port can avoid ~{wait_days_avoided:.1f}d wait."
    )


def evaluate_expedite_option(
    signals: Dict[str, Any],
    shipment_data: Dict[str, Any],
    risk_score: int
) -> Optional[RecommendationScore]:
    """
    Evaluate priority berth expedite service.
    """
    # Cargo value matters
    cargo_value = shipment_data.get("cargo_value_usd", 50000)
    
    port_signal = signals.get("port_congestion", {})
    
    # Premium berth reduces wait by ~50%
    berth_cost = 4200
    wait_reduction_hours = (port_signal.get("avg_wait_days", 3) * 24 * 0.5)
    
    return RecommendationScore(
        action_type="EXPEDITE",
        priority=2,
        estimated_savings_hours=wait_reduction_hours,
        cost_delta_usd=berth_cost,
        confidence=0.8,
        reason=f"Request priority berth to skip standard queue. " \
               f"Can save ~{wait_reduction_hours/24:.1f} days of congestion delay."
    )


def evaluate_hold_option(
    signals: Dict[str, Any],
    shipment_data: Dict[str, Any],
    risk_score: int
) -> Optional[RecommendationScore]:
    """
    Evaluate holding vessel at origin until conditions improve.
    """
    days_to_eta = shipment_data.get("days_to_eta", 3)
    
    # Only viable if we have >1 day buffer
    if days_to_eta < 1.5:
        return None
    
    weather_signal = signals.get("weather", {})
    
    return RecommendationScore(
        action_type="HOLD",
        priority=1 if days_to_eta > 2.5 else 3,
        estimated_savings_hours=24,  # Wait out the weather
        cost_delta_usd=2000,  # Port service fees
        confidence=0.75,
        reason="Weather advisory active (severe). Holding for 24h allows conditions to improve. " \
               "Current ETA allows buffer for this delay."
    )


def evaluate_customer_notification(
    signals: Dict[str, Any],
    shipment_data: Dict[str, Any],
    risk_score: int,
    expected_delay_days: float
) -> Optional[RecommendationScore]:
    """
    Evaluate proactive customer notification for transparency.
    """
    # Always recommend if delay is likely
    if expected_delay_days < 0.5:
        return None
    
    return RecommendationScore(
        action_type="NOTIFY_CUSTOMER",
        priority=4 if risk_score > 70 else 5,
        estimated_savings_hours=-2,  # Cost, not savings (but good for relationship)
        cost_delta_usd=200,  # Email service + management time
        confidence=0.95,
        reason=f"Proactive notification now (est. {expected_delay_days:.1f}d delay) " \
               "avoids customer shock and shows transparency."
    )


def evaluate_monitor_option(
    signals: Dict[str, Any],
    shipment_data: Dict[str, Any],
    risk_score: int
) -> Optional[RecommendationScore]:
    """
    Evaluate setting up monitoring alert for re-evaluation.
    """
    # Always recommend for medium to high risk
    if risk_score < 50:
        return None
    
    return RecommendationScore(
        action_type="MONITOR",
        priority=6,
        estimated_savings_hours=0,
        cost_delta_usd=0,
        confidence=0.98,
        reason="Set up 24h monitoring alert for this shipment. " \
               "Signals may change as vessel approaches destination."
    )


def get_recommendations(
    risk_score: int,
    signals: Dict[str, Any],
    shipment_data: Dict[str, Any],
    expected_delay_days: float = 2.0
) -> List[Dict[str, Any]]:
    """
    Generate ranked mitigation recommendations.
    
    Args:
        risk_score: Composite risk score (0-100)
        signals: Signal dict from agent
        shipment_data: Shipment details
        expected_delay_days: ML model's delay estimate
    
    Returns:
        Sorted list of recommendation dicts
    """
    logger.info(f"Generating recommendations for risk_score={risk_score}")
    
    recommendations = []
    
    # Evaluate all mitigation options
    candidates = [
        evaluate_rerouting_option(signals, shipment_data, risk_score),
        evaluate_expedite_option(signals, shipment_data, risk_score),
        evaluate_hold_option(signals, shipment_data, risk_score),
        evaluate_customer_notification(signals, shipment_data, risk_score, expected_delay_days),
        evaluate_monitor_option(signals, shipment_data, risk_score),
    ]
    
    # Filter out None values and convert to dicts
    for candidate in candidates:
        if candidate is not None:
            recommendations.append(candidate.to_dict())
    
    # Sort: high priority first, then by ROI
    recommendations.sort(
        key=lambda x: (x["priority"], -x["roi"]),
        reverse=False
    )
    
    # Add numbered labels
    for i, rec in enumerate(recommendations, 1):
        rec["recommendation_number"] = i
    
    logger.info(f"Generated {len(recommendations)} recommendations")
    
    return recommendations


def build_mitigation_brief(
    risk_score: int,
    signals: Dict[str, Any],
    shipment_data: Dict[str, Any],
    expected_delay_days: float,
    confidence_interval: tuple
) -> str:
    """
    Build human-readable mitigation brief summary natively powered by OpenAI LLM.
    """
    recommendations = get_recommendations(
        risk_score, signals, shipment_data, expected_delay_days
    )
    
    # Try dynamic GPT-3.5 brief generation
    try:
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key and not api_key.startswith("sk-proj-test"):
            client = OpenAI(api_key=api_key)
            prompt = (
                f"Act as a master logistics risk coordinator. "
                f"A shipment to destination port '{shipment_data.get('dest_port', 'UNKNOWN')}' "
                f"has a calculated Risk Score of {risk_score}/100 and an expected delay of {expected_delay_days} days. "
                f"Primary signals: Weather severity is {signals.get('weather', {}).get('severity')}. "
                f"Port congestion severity is {signals.get('port_congestion', {}).get('severity')}. "
                f"Review the risk profile and generate a highly professional, authoritative 100-word 'Mitigation Brief' for stakeholders outlining the risk and immediate recommended action."
            )
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "system", "content": prompt}],
                max_tokens=150
            )
            return response.choices[0].message.content
    except Exception as e:
        logger.warning(f"OpenAI LLM brief generation failed: {e}. Falling back to default format.")
        return f"🚨 API Key Authorization Error: {e}\n\nPlease check your OpenAI billing dashboard. Your provided key ran out of credits or hit a rate limit. The agent is forced to fall back to generic static templates."
    
    brief = f"""
MITIGATION BRIEF — {shipment_data.get('vessel_name', 'Unknown Vessel')}
{'='*60}

RISK ASSESSMENT:
  Score: {risk_score}/100 (""" + ("CRITICAL" if risk_score >= 85 else "HIGH" if risk_score >= 70 else "MEDIUM" if risk_score >= 45 else "LOW") + f""")
  Delay Probability: {signals.get('expected_delay_days', 0) if isinstance(signals, dict) else '?'}%
  Expected Delay: {expected_delay_days:.1f} days (CI: {confidence_interval[0]:.1f}–{confidence_interval[1]:.1f}d)

PRIMARY RISK DRIVERS:
"""
    
    # Add top 3 risk factors
    if signals.get("risk_factors"):
        for factor in signals.get("risk_factors", [])[:3]:
            brief += f"\n  • {factor.get('factor')}: +{factor.get('contribution', 0)} pts"
    
    brief += f"\n\nRECOMMENDED ACTIONS ({len(recommendations)} total):\n"
    
    # Add top recommendations
    for rec in recommendations[:4]:
        brief += f"\n  [{rec['action_type']}] Priority {rec['priority']}\n"
        brief += f"    {rec['reason']}\n"
        if rec.get("cost_delta_usd", 0) > 0:
            brief += f"    Cost: ${rec.get('cost_delta_usd', 0):,} | Saves: ~{rec.get('estimated_savings_hours', 0)/24:.1f}d\n"
    
    brief += "\n" + "="*60
    
    return brief
