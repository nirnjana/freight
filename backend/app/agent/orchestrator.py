"""
Agent Orchestrator - Main ReAct reasoning loop
Coordinates tools, trace, and ML model for shipment delay prediction
"""
import asyncio
import logging
from typing import Dict, List, Any, Callable, Optional
from datetime import datetime, timedelta
import json

from app.agent.trace import AgentTrace, StepType, get_trace_manager
from app.agent.risk_scorer import compute_risk_metrics
from app.agent.mitigation import get_recommendations, build_mitigation_brief
from app.agent.tools.weather import weather_tool
from app.agent.tools.port import port_tool
from app.agent.tools.news import news_tool
from app.agent.tools.history import history_tool

logger = logging.getLogger(__name__)


class FreightAgent:
    """
    ReAct-based agent for shipment delay prediction.
    
    Reasoning loop:
    1. THOUGHT: Plan which tools to call
    2. ACTION: Dispatch tool calls in parallel
    3. OBSERVATION: Collect tool results with fallback handling
    4. DECISION: Synthesize observations into risk score
    5. FINAL: Output Risk Brief and recommendations
    """
    
    def __init__(self, tools: Optional[Dict[str, Callable]] = None, trace: Optional[AgentTrace] = None):
        self.tools = tools or {
            "weather": weather_tool,
            "port": port_tool,
            "news": news_tool,
            "history": history_tool,
        }
        self.trace = trace
        self.max_steps = 10
        self.step_count = 0
    
    async def run(self, shipment_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main agent execution loop.
        
        Args:
            shipment_data: Shipment details including vessel_name, port, lane, eta, cargo_type, etc.
        
        Returns:
            {
                "risk_score": int,
                "delay_probability": float,
                "expected_delay_days": float,
                "confidence_interval": tuple,
                "risk_factors": list,
                "recommendations": list,
                "trace": TraceStep[],
                "status": "SUCCESS|ERROR"
            }
        """
        logger.info(f"Starting FreightAgent for shipment data: {shipment_data}")
        
        # Create trace if not provided
        if not self.trace:
            shipment_id = shipment_data.get("shipment_id", "unknown")
            self.trace = get_trace_manager().create_trace(shipment_id)
        
        try:
            # ----- STEP 1: INITIAL THOUGHT ----- 
            self.trace.add_step(
                StepType.THOUGHT,
                f"Assessing risk for shipment arriving at {shipment_data.get('port')} in ~{shipment_data.get('days_to_eta', 3)} days. "
                f"Cargo: {shipment_data.get('cargo_type', 'general')}. "
                f"I should gather weather, port congestion, news, and historical data in parallel.",
                {"cargo_type": shipment_data.get("cargo_type"), "eta_days": shipment_data.get("days_to_eta")}
            )
            
            # ----- STEP 2: PARALLEL TOOL DISPATCH -----
            port_code = shipment_data.get("port", "AEJEA")
            lane = shipment_data.get("lane", "UNKNOWN")
            
            self.trace.add_step(
                StepType.ACTION,
                f"Dispatching tools in parallel: weather_tool('{port_code}'), port_tool('{port_code}'), "
                f"news_tool('damages OR strike at {port_code}'), history_tool('{lane}')",
                {"tools": ["weather", "port", "news", "history"], "port": port_code, "lane": lane}
            )
            
            # Execute all tools concurrently
            try:
                weather_data, port_data, news_data, history_data = await asyncio.gather(
                    self.tools["weather"](port_code),
                    self.tools["port"](port_code),
                    self.tools["news"](f"strike OR disruption at {port_code}"),
                    self.tools["history"](lane),
                    return_exceptions=False
                )
            except Exception as e:
                logger.error(f"Tool dispatch error: {e}")
                weather_data = {"severity": "MEDIUM", "source": "DEFAULT"}
                port_data = {"severity": "MEDIUM", "source": "DEFAULT"}
                news_data = {"severity": "LOW", "source": "DEFAULT", "event_count": 0}
                history_data = {"severity": "MEDIUM", "source": "DEFAULT"}
            
            # ----- STEP 3: OBSERVATION SYNTHESIS -----
            signals = {
                "weather": weather_data,
                "port_congestion": port_data,
                "news_sentiment": news_data,
                "historical_baseline": history_data,
            }
            
            observation_text = (
                f"✓ Weather: {weather_data.get('severity')} "
                f"({weather_data.get('wind_kts')} kts, {weather_data.get('visibility_km')}km visibility). "
                f"\n  ✓ Port: {port_data.get('severity')} "
                f"({port_data.get('queue_vessels')} vessels, {port_data.get('avg_wait_days')}d avg wait). "
                f"\n  ✓ News: {news_data.get('severity')} ({news_data.get('event_count')} events). "
                f"\n  ✓ History: {history_data.get('severity')} "
                f"({history_data.get('avg_delay_days')}d avg delay on this lane)."
            )
            
            self.trace.add_step(
                StepType.OBSERVATION,
                observation_text,
                {
                    "weather": {"severity": weather_data.get("severity"), "wind_kts": weather_data.get("wind_kts")},
                    "port": {"severity": port_data.get("severity"), "queue": port_data.get("queue_vessels")},
                    "news": {"severity": news_data.get("severity"), "count": news_data.get("event_count")},
                    "history": {"severity": history_data.get("severity"), "avg_delay": history_data.get("avg_delay_days")}
                }
            )
            
            # Store signals in scratchpad
            self.trace.update_scratchpad("signals", signals)
            
            # ----- STEP 4: SYNTHESIS & DECISION -----
            self.trace.add_step(
                StepType.DECISION,
                f"Signals show mixed risk profile. Primary drivers: "
                f"{'port congestion' if port_data.get('severity') == 'HIGH' else 'other factors'}. "
                f"Running ML inference to compute composite risk score and mitigation options.",
                {"inference": "xgboost", "signals_count": len([s for s in signals.values() if s.get('source') != 'DEFAULT'])}
            )
            
            # Add days_to_eta and other contextual features
            shipment_with_context = shipment_data.copy()
            shipment_with_context["days_to_eta"] = shipment_data.get("days_to_eta", 3)
            shipment_with_context["season_index"] = self._get_season_index()
            
            # Compute risk metrics (includes ML inference)
            risk_metrics = compute_risk_metrics(signals, shipment_with_context)
            self.trace.update_scratchpad("risk_metrics", risk_metrics)
            
            # ----- STEP 5: GENERATE RECOMMENDATIONS -----
            recommendations = get_recommendations(
                risk_score=risk_metrics["risk_score"],
                signals=signals,
                shipment_data=shipment_with_context,
                expected_delay_days=risk_metrics["expected_delay_days"]
            )
            self.trace.update_scratchpad("recommendations", recommendations)
            
            recommendation_text = (
                f"Generated {len(recommendations)} ranked mitigation options. "
                f"Top action: {recommendations[0].get('action_type') if recommendations else 'MONITOR'}."
            )
            
            self.trace.add_step(
                StepType.ACTION,
                recommendation_text,
                {"recommendation_count": len(recommendations), "top_action": recommendations[0].get("action_type") if recommendations else None}
            )
            
            # ----- FINAL ANSWER -----
            brief = build_mitigation_brief(
                risk_metrics["risk_score"],
                signals,
                shipment_with_context,
                risk_metrics["expected_delay_days"],
                tuple(risk_metrics["confidence_interval"])
            )
            
            self.trace.add_step(
                StepType.FINAL,
                f"Risk assessment complete. Risk Score: {risk_metrics['risk_score']}/100. "
                f"Delay Probability: {risk_metrics['delay_probability']}. "
                f"Estimated delay: {risk_metrics['expected_delay_days']} days. "
                f"Key recommendation: {recommendations[0].get('action_type') if recommendations else 'MONITOR'}.",
                {"risk_score": risk_metrics["risk_score"], "actions": len(recommendations)}
            )
            
            self.trace.finalize("completed")
            
            # Return full result
            result = {
                "risk_score": risk_metrics["risk_score"],
                "delay_probability": risk_metrics["delay_probability"],
                "expected_delay_days": risk_metrics["expected_delay_days"],
                "confidence_interval": risk_metrics["confidence_interval"],
                "risk_factors": risk_metrics["risk_factors"],
                "recommendations": recommendations,
                "brief": brief,
                "trace": self.trace.to_dict(),
                "status": "SUCCESS"
            }
            
            logger.info(f"Agent run complete. Risk: {result['risk_score']}, Status: {result['status']}")
            return result
            
        except Exception as e:
            logger.error(f"Agent execution failed: {e}", exc_info=True)
            self.trace.finalize("error")
            self.trace.add_step(
                StepType.ERROR,
                f"Agent execution error: {str(e)}",
                {"error_type": type(e).__name__}
            )
            
            return {
                "risk_score": 50,
                "delay_probability": 0.5,
                "expected_delay_days": 2.0,
                "confidence_interval": [0.5, 3.5],
                "risk_factors": [{"factor": "Error", "contribution": 0, "value": str(e)}],
                "recommendations": [],
                "brief": f"Error during analysis: {str(e)}",
                "trace": self.trace.to_dict(),
                "status": "ERROR"
            }
    
    def _get_season_index(self) -> float:
        """Get seasonal index (1-4) for current month"""
        month = datetime.now().month
        return ((month - 1) // 3) + 1


async def run_agent_for_shipment(
    shipment_id: str,
    shipment_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Convenience function to run agent for a shipment.
    """
    agent = FreightAgent()
    shipment_data["shipment_id"] = shipment_id
    return await agent.run(shipment_data)
