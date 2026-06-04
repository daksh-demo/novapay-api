# src/models/transaction.py
"""
Transaction SQLAlchemy model and domain logic.
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import Column, String, BigInteger, Enum, JSON, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from src.db import Base


class TransactionStatus(str, enum.Enum):
    created     = "created"
    processing  = "processing"
    completed   = "completed"
    failed      = "failed"
    refunding   = "refunding"
    refunded    = "refunded"


class Transaction(Base):
    __tablename__ = "transactions"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id       = Column(String, nullable=False, index=True)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    amount_paise    = Column(BigInteger, nullable=False)   # Always store in smallest unit
    currency        = Column(String(3), default="INR")
    status          = Column(Enum(TransactionStatus), default=TransactionStatus.created, index=True)
    processor_ref   = Column(String, nullable=True)        # Stripe/Razorpay payment ID
    description     = Column(String(500), default="")
    metadata        = Column(JSON, default=dict)
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def amount_rupees(self) -> float:
        """Convenience — never use this for calculations, only for display."""
        return self.amount_paise / 100

    def can_refund(self) -> bool:
        return self.status == TransactionStatus.completed

    def __repr__(self):
        return f"<Transaction {self.id} ₹{self.amount_rupees:.2f} {self.status}>"
