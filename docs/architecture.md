# System Architecture

## Overview

NovaPay processes payment transactions for B2B SaaS platforms. Our architecture is built around an event-driven microservices model deployed on AWS ECS Fargate.

## High-Level Diagram

```
[Client Apps]
     │
     ▼
[API Gateway + WAF]
     │
     ▼
[NovaPay REST API]  ──── [Redis Cache]
     │
     ├──► [PostgreSQL (Primary DB)]
     │         └─► [Read Replicas ×2]
     │
     └──► [RabbitMQ]
               │
               ├──► [Payment Worker]
               ├──► [Notification Worker]
               └──► [Reconciliation Worker]
```

## Services

### API Service
- **Port:** 8000
- **Framework:** FastAPI + Uvicorn
- **Autoscaling:** 2–20 instances based on CPU/request count
- **Health check:** `GET /health`

### Payment Worker
- Processes `payment.created` events from RabbitMQ
- Calls downstream processor (Stripe / Razorpay) with retry logic
- Publishes `payment.completed` or `payment.failed` on result
- Max concurrency: 10 messages

### Notification Worker
- Listens to `payment.completed`, `payment.failed`, `kyc.approved`
- Sends email (SendGrid) and push (FCM)
- Dead-letter queue after 3 retries

### Reconciliation Worker
- Runs daily at 02:00 UTC via scheduled ECS task
- Compares our ledger against processor statements
- Opens a Jira ticket automatically on discrepancies > ₹500

## Database Schema (key tables)

```sql
-- Users
CREATE TABLE users (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id   VARCHAR NOT NULL,
    email       VARCHAR NOT NULL UNIQUE,
    phone       VARCHAR,
    kyc_status  VARCHAR DEFAULT 'pending',  -- pending | approved | rejected
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Transactions
CREATE TABLE transactions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       VARCHAR NOT NULL,
    user_id         UUID REFERENCES users(id),
    amount_paise    BIGINT NOT NULL,         -- always store in smallest unit
    currency        VARCHAR(3) DEFAULT 'INR',
    status          VARCHAR DEFAULT 'created', -- created | processing | completed | failed | refunded
    processor_ref   VARCHAR,                  -- Stripe/Razorpay payment ID
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Ledger
CREATE TABLE ledger_entries (
    id              SERIAL PRIMARY KEY,
    transaction_id  UUID REFERENCES transactions(id),
    account_id      VARCHAR NOT NULL,
    entry_type      VARCHAR NOT NULL,  -- debit | credit
    amount_paise    BIGINT NOT NULL,
    balance_after   BIGINT NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

## Secrets Management

All secrets are stored in **AWS Secrets Manager** and injected as environment variables into ECS task definitions at deploy time. **Never hardcode secrets.** See [engineering-standards.md](../policies/engineering-standards.md).

Secret naming convention: `novapay/{env}/{service}/{key}`
Example: `novapay/prod/api/stripe_secret_key`

## Data Residency

All user PII and transaction data is stored in `ap-south-1` (Mumbai). Logs are retained for 90 days in CloudWatch, then archived to S3 Glacier.
