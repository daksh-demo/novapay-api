# API Reference

Base URL: `https://api.novapay.in/v1`

All requests require:
```
Authorization: Bearer <api_key>
Content-Type: application/json
X-Tenant-ID: <your_tenant_id>
```

## Authentication

### Get an API Key
API keys are issued per tenant via the dashboard. Keys have two scopes:
- `read` — GET endpoints only
- `full` — all endpoints including mutations

API keys never expire but can be rotated from Settings → API Keys.

### Error Codes

| Code | Meaning |
|------|---------|
| 401 | Missing or invalid API key |
| 403 | Key lacks required scope |
| 422 | Request body validation failed |
| 429 | Rate limit exceeded (100 req/min per key) |
| 500 | Internal error — auto-paged to on-call |

---

## Transactions

### Create Transaction

```http
POST /v1/transactions
```

**Body:**
```json
{
  "user_id": "uuid",
  "amount_paise": 50000,
  "currency": "INR",
  "description": "Order #1042",
  "metadata": {
    "order_id": "1042",
    "product": "Pro Plan"
  }
}
```

**Response:**
```json
{
  "id": "txn_abc123",
  "status": "created",
  "amount_paise": 50000,
  "currency": "INR",
  "created_at": "2025-06-01T10:30:00Z"
}
```

**Notes:**
- `amount_paise` must be a positive integer (smallest currency unit)
- Minimum transaction: ₹1 (100 paise)
- Maximum transaction: ₹10,00,000 (configurable per tenant)

---

### Get Transaction

```http
GET /v1/transactions/{id}
```

---

### List Transactions

```http
GET /v1/transactions?status=completed&from=2025-01-01&to=2025-06-01&limit=50
```

Query params: `status`, `user_id`, `from`, `to`, `limit` (max 200), `cursor`

---

### Refund a Transaction

```http
POST /v1/transactions/{id}/refund
```

**Body:**
```json
{
  "amount_paise": 50000,
  "reason": "customer_request"
}
```

Partial refunds are supported. `reason` must be one of: `duplicate`, `fraudulent`, `customer_request`.

---

## Users

### Create User

```http
POST /v1/users
```

**Body:**
```json
{
  "email": "user@example.com",
  "phone": "+919876543210",
  "name": "Priya Sharma"
}
```

---

### Trigger KYC

```http
POST /v1/users/{id}/kyc
```

Initiates the KYC flow via Digio. Sends an OTP to the user's registered mobile. The webhook `kyc.approved` or `kyc.rejected` fires when Digio completes verification (usually within 60 seconds).

---

## Webhooks

Register a webhook URL in the dashboard (Settings → Webhooks). We POST a signed payload to your URL within 500ms of each event.

### Signature Verification

```python
import hmac, hashlib

def verify_webhook(payload: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)
```

The signature is sent in the `X-NovaPay-Signature` header.

### Events

| Event | Trigger |
|-------|---------|
| `payment.completed` | Transaction reaches completed status |
| `payment.failed` | Transaction fails after all retries |
| `refund.completed` | Refund settles with processor |
| `kyc.approved` | User KYC passes |
| `kyc.rejected` | User KYC fails |
| `dispute.opened` | Chargeback raised by user's bank |
