from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import logging

from app.db.database import get_db
from app.api.auth import get_current_user
from app.db.models import User
from app.api.schemas import ShipmentAnalysisRequest, ShipmentOut
from app.controllers.shipment_controller import ShipmentController

router = APIRouter(prefix="/api/v1/shipments", tags=["shipments"])
logger = logging.getLogger(__name__)

@router.post("/analyze", status_code=202)
def analyze_shipment(
    request: ShipmentAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submits a new shipment for ML risk analysis.
    Task is processed asynchronously. Returns Task ID queue handle.
    """
    logger.info(f"User {current_user.id} requested analysis for {request.vessel_name}")
    return ShipmentController.create_and_analyze(db, str(current_user.id), request)

@router.get("", response_model=List[ShipmentOut])
def list_shipments(
    skip: int = 0, 
    limit: int = 100, 
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all recent shipments. 
    PII logic applies natively via Pydantic response_model filtering out email/full_name.
    """
    logger.info(f"Fetching shipments list for user {current_user.id}")
    return ShipmentController.get_shipments(db, skip, limit)
