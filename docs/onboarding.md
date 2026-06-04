# Engineering Onboarding Guide

Welcome to NovaPay Engineering! This guide gets you productive in your first week.

## Day 1: Access Setup

### Accounts to Request
Request all of these via the #it-helpdesk Slack channel on Day 1:

- [ ] GitHub — org: `novapay-eng`
- [ ] AWS SSO — your manager approves the team-appropriate role
- [ ] Datadog — auto-provisioned on first login via Google SSO
- [ ] Jira — project `PAY` (payments), `PLT` (platform)
- [ ] PagerDuty — added to on-call rotation after 30 days
- [ ] Figma — for product squads only

### Local Dev Setup

```bash
# 1. Install prerequisites (macOS)
brew install python@3.12 postgresql redis docker

# 2. Clone the primary repos
mkdir ~/novapay && cd ~/novapay
git clone git@github.com:novapay-eng/novapay-api.git
git clone git@github.com:novapay-eng/novapay-dashboard.git

# 3. Setup API
cd novapay-api
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env   # then fill in secrets from 1Password vault "NovaPay Dev"

# 4. Start local services
docker compose up -d

# 5. Run DB migrations
alembic upgrade head

# 6. Verify
pytest tests/ -v       # all tests should pass
uvicorn src.main:app --reload   # API at localhost:8000
```

## Day 2–3: Codebase Orientation

### Key Files to Read

| File | Why |
|------|-----|
| `src/main.py` | App entry point — router mounts, middleware |
| `src/api/transactions.py` | Core transaction flow |
| `src/workers/payment_worker.py` | Async processing logic |
| `src/models/transaction.py` | SQLAlchemy model + business rules |
| `docs/architecture.md` | System design |
| `policies/engineering-standards.md` | How we write code |

### Running Tests

```bash
# Unit tests only (fast, no DB needed)
SKIP_INTEGRATION=1 pytest tests/unit/ -v

# Full suite (requires docker compose up -d)
pytest tests/ -v

# Single test
pytest tests/unit/test_transactions.py::test_refund_partial -v
```

## Week 1: First Contribution

Every engineer ships something in their first week. Your manager will assign a `good-first-issue` ticket. The typical flow:

1. Pick up ticket from Jira (move to "In Progress")
2. Create a branch: `git checkout -b feat/PAY-123-short-description`
3. Write code + tests (aim for >80% coverage on new code)
4. Open PR → auto-assigns 2 reviewers from your squad
5. Pass CI + 2 approvals → merge to `main`
6. Deploy happens automatically (see [Deployment Guide](deployment.md))

## Contacts

| Need | Contact |
|------|---------|
| Access / laptop issues | IT Helpdesk (#it-helpdesk) |
| Codebase questions | Your squad's senior engineer |
| Production incident | PagerDuty → #incidents |
| Security concern | security@novapay.in (never post in Slack) |
| Payroll / HR | hr@novapay.in |
