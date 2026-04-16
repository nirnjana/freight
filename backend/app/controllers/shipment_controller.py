from sqlalchemy.orm import Session
from uuid import uuid4
from fastapi import HTTPException
import logging
from app.db.models import Shipment, User
from app.api.schemas import ShipmentAnalysisRequest
from app.worker.tasks import process_shipment_risk

logger = logging.getLogger(__name__)

class ShipmentController:
    @staticmethod
    def create_and_analyze(db: Session, shipper_id: str, request: ShipmentAnalysisRequest):
        """
        Business logic for creating a shipment and queueing it to Celery.
        Idempotency is achieved by passing a unique idempotency key based on shipper + vessel + eta
        """
        # 1. Create Shipment in Postgres (Singleton DB connected via inject)
        try:
            new_shipment = Shipment(
                vessel_name=request.vessel_name,
                dest_port=request.dest_port,
                origin_port="UNK", # simplified for demo
                eta=request.eta,
                cargo_type=request.cargo_type,
                shipper_id=shipper_id,
                cargo_value_usd=100000 
            )
            db.add(new_shipment)
            db.commit()
            db.refresh(new_shipment)
            
            logger.info(f"Shipment {new_shipment.id} created successfully.")
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create shipment: {e}")
            raise HTTPException(status_code=500, detail="Database failure creating shipment")

        # 2. Derive deterministic idempotency key for the queue
        idemp_key = f"{shipper_id}-{request.vessel_name}-{request.eta.strftime('%Y%m%d')}"

        # 3. Offload to Atomic Async Worker
        logger.info(f"Dispatching to Celery queue... atomic idempotency key: {idemp_key}")
        task = process_shipment_risk.delay(str(new_shipment.id), idemp_key)
        
        return {
            "msg": "Analysis dispatched asynchronously",
            "shipment_id": new_shipment.id,
            "task_id": task.id
        }

    @staticmethod
    def get_shipments(db: Session, skip: int = 0, limit: int = 100):
        # The schema handles removing PII (email, fullname) from the User lookup
        return db.query(Shipment).offset(skip).limit(limit).all()
