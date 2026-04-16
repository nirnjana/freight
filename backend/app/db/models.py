import os
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime, ForeignKey, BigInteger, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy_utils import StringEncryptedType
from sqlalchemy_utils.types.encrypted.encrypted_type import FernetEngine
from passlib.context import CryptContext

from .database import Base

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Ideally passed via env var, but hardcoded fallback for dev
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", "uO6nQ4Y1oRyL4pG1c1O5a7C-BcVr_K12hM-B2s7t6pI=") 

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Encrypted Email PII
    email = Column(
        StringEncryptedType(String, ENCRYPTION_KEY, FernetEngine), 
        unique=True, index=True, nullable=False
    )
    # Encrypted Name PII
    full_name = Column(
        StringEncryptedType(String, ENCRYPTION_KEY, FernetEngine),
        nullable=False
    )
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="viewer") # "viewer" or "admin"
    mfa_enabled = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def verify_password(self, password: str):
        return pwd_context.verify(password, self.hashed_password)

    def set_password(self, password: str):
        self.hashed_password = pwd_context.hash(password)


class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vessel_name = Column(String, index=True)
    vessel_imo = Column(String)
    origin_port = Column(String(5))
    dest_port = Column(String(5))
    eta = Column(DateTime)
    cargo_type = Column(String)
    cargo_value_usd = Column(BigInteger)
    shipper_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    actual_arrival = Column(DateTime, nullable=True)
    delay_days = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Note: SQLite does not support COMPUTED columns easily the way Postgres does.
    # In PostgreSQL we would use `Column(String, Computed("origin_port || '→' || dest_port"))`.
    # For cross-compatibility, we can use a property or standard column.
    
    events = relationship("RiskEvent", back_populates="shipment")
    shipper = relationship("User")

    @property
    def lane(self):
        return f"{self.origin_port}→{self.dest_port}"


class RiskEvent(Base):
    __tablename__ = "risk_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    shipment_id = Column(UUID(as_uuid=True), ForeignKey("shipments.id"))
    event_type = Column(String) # weather, congestion, news
    severity = Column(String)
    raw_payload = Column(JSON)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    shipment = relationship("Shipment", back_populates="events")
