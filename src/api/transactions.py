# src/api/transactions.py
"""
Transaction endpoints — create, retrieve, list, refund.
All amounts are in paise (smallest currency unit).
"""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, validator
from loguru import logger

from src.models.transaction import Transaction, TransactionStatus
from src.deps import get_current_tenant, get_db

router = APIRouter(prefix="/v1/transactions", tags=["Transactions"])

MIN_AMOUNT_PAISE = 100        # ₹1
MAX_AMOUNT_PAISE = 100_000_000  # ₹10,00,000 (default; overridable per tenant)


class CreateTransactionRequest(BaseModel):
    user_id: UUID
    amount_paise: int = Field(..., gt=0)
    currency: str = Field(default="INR", max_length=3)
    description: str = Field(default="", max_length=500)
    metadata: dict = Field(default_factory=dict)

    @validator("amount_paise")
    def validate_amount(cls, v):
        if v < MIN_AMOUNT_PAISE:
            raise ValueError(f"Minimum transaction is {MIN_AMOUNT_PAISE} paise (₹1)")
        if v > MAX_AMOUNT_PAISE:
            raise ValueError(f"Maximum transaction is {MAX_AMOUNT_PAISE} paise")
        return v


class RefundRequest(BaseModel):
    amount_paise: int = Field(..., gt=0)
    reason: str = Field(..., pattern="^(duplicate|fraudulent|customer_request)$")


@router.post("/", status_code=201)
def create_transaction(
    body: CreateTransactionRequest,
    tenant=Depends(get_current_tenant),
    db=Depends(get_db),
):
    """
    Create a new transaction. Returns immediately with status='created'.
    Actual processing happens asynchronously via the payment worker.
    """
    txn = Transaction(
        tenant_id=tenant.id,
        user_id=body.user_id,
        amount_paise=body.amount_paise,
        currency=body.currency,
        description=body.description,
        metadata=body.metadata,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)

    # Publish to payment worker queue
    from src.workers.publisher import publish
    publish("payment.created", {"transaction_id": str(txn.id)})

    logger.info(f"[{tenant.id}] Transaction created: {txn.id} amount={body.amount_paise}")
    return txn


@router.get("/{transaction_id}")
def get_transaction(
    transaction_id: UUID,
    tenant=Depends(get_current_tenant),
    db=Depends(get_db),
):
    txn = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.tenant_id == tenant.id,   # tenant isolation
    ).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn


@router.get("/")
def list_transactions(
    status: str | None = None,
    user_id: UUID | None = None,
    limit: int = 50,
    cursor: str | None = None,
    tenant=Depends(get_current_tenant),
    db=Depends(get_db),
):
    if limit > 200:
        raise HTTPException(status_code=422, detail="limit cannot exceed 200")

    query = db.query(Transaction).filter(Transaction.tenant_id == tenant.id)
    if status:
        query = query.filter(Transaction.status == status)
    if user_id:
        query = query.filter(Transaction.user_id == user_id)

    return query.order_by(Transaction.created_at.desc()).limit(limit).all()


@router.post("/{transaction_id}/refund")
def refund_transaction(
    transaction_id: UUID,
    body: RefundRequest,
    tenant=Depends(get_current_tenant),
    db=Depends(get_db),
):
    txn = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.tenant_id == tenant.id,
    ).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if txn.status != TransactionStatus.completed:
        raise HTTPException(status_code=400, detail="Only completed transactions can be refunded")
    if body.amount_paise > txn.amount_paise:
        raise HTTPException(status_code=400, detail="Refund amount exceeds original transaction")

    txn.status = TransactionStatus.refunding
    db.commit()

    from src.workers.publisher import publish
    publish("refund.created", {
        "transaction_id": str(txn.id),
        "refund_amount_paise": body.amount_paise,
        "reason": body.reason,
    })

    logger.info(f"[{tenant.id}] Refund initiated: {txn.id} amount={body.amount_paise}")
    return {"status": "refund_initiated", "transaction_id": str(txn.id)}
