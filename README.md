# NovaPay Internal Engineering Wiki

Welcome to the NovaPay engineering repository. This repo contains our core API, background workers, and internal documentation.

## Quick Links
- [Architecture Overview](docs/architecture.md)
- [API Reference](docs/api-reference.md)
- [Onboarding Guide](docs/onboarding.md)
- [Deployment Guide](docs/deployment.md)
- [Engineering Policies](policies/engineering-standards.md)

## Tech Stack

| Layer | Technology |
|-------|------------|
| API | Python + FastAPI |
| Database | PostgreSQL (primary), Redis (cache) |
| Queue | RabbitMQ |
| Infra | AWS (ECS Fargate, RDS, ElastiCache) |
| CI/CD | GitHub Actions → ECR → ECS |
| Monitoring | Datadog + PagerDuty |

## Repositories

| Repo | Description |
|------|-------------|
| `novapay-api` (this repo) | Core REST API |
| `novapay-dashboard` | React frontend |
| `novapay-data-pipeline` | Spark ETL jobs |
| `novapay-infra` | Terraform modules |

## Getting Started

```bash
# Clone
git clone https://github.com/novapay-eng/novapay-api
cd novapay-api

# Install dependencies
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Copy env
cp .env.example .env

# Start local services
docker compose up -d   # PostgreSQL + Redis + RabbitMQ

# Run migrations
alembic upgrade head

# Start server
uvicorn src.main:app --reload --port 8000
```

## Team

| Squad | Slack | Owns |
|-------|-------|------|
| Payments Core | #squad-payments | Transactions, Ledger |
| Identity | #squad-identity | Auth, KYC, Users |
| Platform | #squad-platform | Infra, CI/CD, Observability |
| Growth | #squad-growth | Onboarding, Referrals |
