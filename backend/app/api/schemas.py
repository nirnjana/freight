from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

class ShipmentAnalysisRequest(BaseModel):
    vessel_name: str
    dest_port: str
    eta: datetime
    cargo_type: str

class RiskFactor(BaseModel):
    factor: str
    contribution: float
    value: str

class ShipmentAnalysisResponse(BaseModel):
    shipment_id: UUID
    risk_score: int
    delay_probability: float
    expected_delay_days: float
    confidence_interval: List[float]
    risk_factors: List[RiskFactor]
    llm_narrative: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class UserPublic(BaseModel):
    id: UUID
    role: str
    mfa_enabled: bool
    created_at: datetime
    # Intentionally omitted: full_name and email (PII)

class ShipmentOut(BaseModel):
    id: UUID
    vessel_name: str
    vessel_imo: Optional[str]
    origin_port: str
    dest_port: str
    eta: datetime
    cargo_type: str
    cargo_value_usd: int
    delay_days: Optional[float]
    lane: str
    
    # Nested representation without exposing PII
    shipper: Optional[UserPublic]

    model_config = ConfigDict(from_attributes=True)
