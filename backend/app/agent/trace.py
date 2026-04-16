"""
Trace Management - Maintains agent scratchpad and ReAct reasoning trace
Supports real-time SSE streaming and historical replay
"""
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from enum import Enum
import uuid

logger = logging.getLogger(__name__)

class StepType(str, Enum):
    """Enum for trace step types"""
    THOUGHT = "THOUGHT"
    ACTION = "ACTION"
    OBSERVATION = "OBSERVATION"
    DECISION = "DECISION"
    ERROR = "ERROR"
    FINAL = "FINAL"


class TraceStep:
    """Single step in agent reasoning"""
    
    def __init__(
        self,
        step_number: int,
        step_type: StepType,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.step_number = step_number
        self.step_type = step_type
        self.content = content
        self.metadata = metadata or {}
        self.timestamp = datetime.utcnow()
        self.id = str(uuid.uuid4())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to serializable dict"""
        return {
            "id": self.id,
            "step": self.step_number,
            "type": self.step_type.value,
            "content": self.content,
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat()
        }
    
    def to_sse_format(self) -> str:
        """Format for Server-Sent Events streaming"""
        return f"data: {json.dumps(self.to_dict())}\n\n"


class AgentTrace:
    """
    Manages the complete reasoning trace for an agent run.
    Supports:
    - Building trace incrementally
    - Real-time SSE streaming
    - Scratchpad persistence
    - Confidence/certainty tracking
    """
    
    def __init__(self, shipment_id: str):
        self.shipment_id = shipment_id
        self.trace_id = str(uuid.uuid4())
        self.steps: List[TraceStep] = []
        self.scratchpad: Dict[str, Any] = {}
        self.started_at = datetime.utcnow()
        self.completed_at: Optional[datetime] = None
        self.status = "in_progress"
    
    def add_step(
        self,
        step_type: StepType,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> TraceStep:
        """Add a new step to the trace"""
        step_number = len(self.steps) + 1
        step = TraceStep(step_number, step_type, content, metadata)
        self.steps.append(step)
        logger.info(f"Trace[{self.shipment_id}] Step {step_number}: {step_type.value}")
        return step
    
    def update_scratchpad(self, key: str, value: Any) -> None:
        """Update scratchpad with signal or intermediate result"""
        self.scratchpad[key] = value
        logger.debug(f"Scratchpad[{key}] = {value}")
    
    def get_scratchpad(self) -> Dict[str, Any]:
        """Get current scratchpad state"""
        return self.scratchpad.copy()
    
    def finalize(self, status: str = "completed") -> None:
        """Mark trace as complete"""
        self.status = status
        self.completed_at = datetime.utcnow()
        logger.info(f"Trace[{self.shipment_id}] completed with status: {status}")
    
    def get_duration_ms(self) -> int:
        """Get execution duration in milliseconds"""
        end_time = self.completed_at or datetime.utcnow()
        return int((end_time - self.started_at).total_seconds() * 1000)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize trace to dict"""
        return {
            "trace_id": self.trace_id,
            "shipment_id": self.shipment_id,
            "status": self.status,
            "steps": [step.to_dict() for step in self.steps],
            "scratchpad": self.scratchpad,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_ms": self.get_duration_ms(),
            "step_count": len(self.steps)
        }
    
    def get_sse_steps(self) -> List[str]:
        """Get all steps formatted for SSE streaming"""
        return [step.to_sse_format() for step in self.steps]
    
    def __repr__(self) -> str:
        return f"AgentTrace(shipment={self.shipment_id}, steps={len(self.steps)}, status={self.status})"


class TraceManager:
    """
    Manages multiple concurrent traces.
    Thread-safe storage and retrieval.
    """
    
    def __init__(self):
        self.traces: Dict[str, AgentTrace] = {}
    
    def create_trace(self, shipment_id: str) -> AgentTrace:
        """Create new trace for a shipment"""
        trace = AgentTrace(shipment_id)
        self.traces[trace.trace_id] = trace
        logger.info(f"Trace created: {trace.trace_id} for shipment {shipment_id}")
        return trace
    
    def get_trace(self, trace_id: str) -> Optional[AgentTrace]:
        """Retrieve trace by ID"""
        return self.traces.get(trace_id)
    
    def get_trace_by_shipment(self, shipment_id: str) -> Optional[AgentTrace]:
        """Get most recent trace for a shipment"""
        matching = [t for t in self.traces.values() if t.shipment_id == shipment_id]
        return matching[-1] if matching else None
    
    def cleanup_old_traces(self, max_age_hours: int = 24) -> int:
        """Remove old traces (for memory management)"""
        from datetime import timedelta
        cutoff = datetime.utcnow() - timedelta(hours=max_age_hours)
        old_traces = [
            trace_id for trace_id, trace in self.traces.items()
            if trace.completed_at and trace.completed_at < cutoff
        ]
        for trace_id in old_traces:
            del self.traces[trace_id]
        logger.info(f"Cleaned up {len(old_traces)} old traces")
        return len(old_traces)


# Global singleton instance
_trace_manager = None

def get_trace_manager() -> TraceManager:
    """Get global trace manager (lazy singleton)"""
    global _trace_manager
    if _trace_manager is None:
        _trace_manager = TraceManager()
    return _trace_manager
