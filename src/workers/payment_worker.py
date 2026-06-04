# src/workers/payment_worker.py
"""
Payment Worker — consumes payment.created events from RabbitMQ,
calls the payment processor, and publishes the result.

Retry policy:
  - Attempt 1: immediate
  - Attempt 2: 30s delay
  - Attempt 3: 5min delay
  - After 3 failures: move to dead-letter queue, open Jira ticket
"""
import time
import json
from loguru import logger
from src.processors import get_processor   # returns Stripe or Razorpay client
from src.models.transaction import TransactionStatus
from src.db import SessionLocal
from src.workers.publisher import publish

MAX_RETRIES = 3
RETRY_DELAYS = [0, 30, 300]  # seconds


def handle_payment_created(message: dict) -> None:
    """
    Main handler. Called by the RabbitMQ consumer for each payment.created event.
    """
    transaction_id = message["transaction_id"]
    attempt = message.get("attempt", 1)

    db = SessionLocal()
    try:
        from src.models.transaction import Transaction
        txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not txn:
            logger.error(f"Transaction {transaction_id} not found — dropping message")
            return

        if txn.status not in (TransactionStatus.created, TransactionStatus.processing):
            logger.warning(f"Transaction {transaction_id} already in status {txn.status} — skipping")
            return

        txn.status = TransactionStatus.processing
        db.commit()

        processor = get_processor(txn.tenant_id)
        logger.info(f"[{txn.tenant_id}] Processing {transaction_id} via {processor.name}")

        result = processor.charge(
            amount=txn.amount_paise,
            currency=txn.currency,
            metadata={"transaction_id": transaction_id, "tenant_id": txn.tenant_id},
        )

        txn.status = TransactionStatus.completed
        txn.processor_ref = result["processor_ref"]
        db.commit()

        publish("payment.completed", {
            "transaction_id": transaction_id,
            "processor_ref": result["processor_ref"],
        })
        logger.success(f"[{txn.tenant_id}] Payment completed: {transaction_id}")

    except Exception as e:
        logger.error(f"[{txn.tenant_id if txn else '?'}] Payment failed attempt {attempt}: {e}")

        if attempt < MAX_RETRIES:
            delay = RETRY_DELAYS[attempt]
            logger.info(f"Retrying {transaction_id} in {delay}s (attempt {attempt + 1})")
            time.sleep(delay)
            publish("payment.created", {
                "transaction_id": transaction_id,
                "attempt": attempt + 1,
            })
        else:
            # Exhausted retries — mark failed and alert
            if txn:
                txn.status = TransactionStatus.failed
                db.commit()

            publish("payment.failed", {"transaction_id": transaction_id, "error": str(e)})
            _open_jira_ticket(transaction_id, str(e))

    finally:
        db.close()


def _open_jira_ticket(transaction_id: str, error: str) -> None:
    """Open a P1 Jira ticket in the PAY project for payment failures."""
    try:
        from src.integrations.jira import create_ticket
        create_ticket(
            project="PAY",
            summary=f"Payment failure: {transaction_id}",
            description=f"Transaction {transaction_id} failed after {MAX_RETRIES} attempts.\n\nError: {error}",
            priority="High",
            labels=["payment-failure", "worker-alert"],
        )
    except Exception as jira_err:
        logger.error(f"Failed to open Jira ticket for {transaction_id}: {jira_err}")
