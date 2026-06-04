# Deployment Guide

## Environments

| Env | URL | Branch | Deploy trigger |
|-----|-----|--------|---------------|
| Local | localhost:8000 | any | manual |
| Staging | staging-api.novapay.in | `main` | auto on merge |
| Production | api.novapay.in | `main` (tagged) | manual approval |

## How Deployments Work

1. **Merge to `main`** → GitHub Actions builds Docker image → pushes to ECR → deploys to ECS Staging automatically
2. **Production release** → engineer runs `./scripts/release.sh v1.4.2` → creates git tag → GH Actions deploys to ECS Prod after Slack approval from any Platform team member

## Release Script

```bash
# Create and push a release tag (triggers prod deploy)
./scripts/release.sh v1.4.2

# What it does:
# 1. Runs full test suite
# 2. Bumps version in pyproject.toml
# 3. Creates annotated git tag
# 4. Pushes tag — triggers .github/workflows/deploy-prod.yml
# 5. Posts to #deployments Slack channel
```

## Rollback

If a prod deploy causes issues:

```bash
# Option 1: Roll back ECS to previous task definition
aws ecs update-service \
  --cluster novapay-prod \
  --service novapay-api \
  --task-definition novapay-api:PREVIOUS_REVISION

# Option 2: Redeploy previous git tag
git checkout v1.4.1
./scripts/release.sh v1.4.1-hotfix
```

Average rollback time: **< 3 minutes**.

## Database Migrations

- All migrations use **Alembic**
- Migrations run automatically in the ECS startup command before the server starts
- Write **backward-compatible** migrations only (add columns with defaults, never drop live)
- Dropping a column requires a 2-step process: (1) deploy code that stops using the column, (2) deploy migration that drops it

## Zero-Downtime Deploys

ECS performs a rolling deploy: new tasks start before old ones stop. To support this:
- All DB migrations must be backward-compatible (old code + new schema must coexist)
- Use feature flags in LaunchDarkly to decouple code deploy from feature rollout
- Heavy background jobs should be idempotent (safe to run twice)

## On-Call Runbook

If PagerDuty pages you:

1. Check Datadog dashboard: `novapay-api` service → look for error rate spike
2. Check recent deploys in #deployments Slack
3. If deploy is the cause → rollback immediately, investigate later
4. If no recent deploy → check RDS connections, RabbitMQ queue depth
5. Post incident summary in #incidents within 30 min of resolution

Escalation: if you can't resolve in 15 min, ping `@platform-oncall` in Slack.
