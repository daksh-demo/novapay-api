# Engineering Standards & Code Policies

## Code Review

- **Minimum 2 approvals** before merging (1 from squad, 1 from any engineer)
- PRs should be < 400 lines changed — split larger work into stacked PRs
- Reviewer SLA: respond within 1 business day
- Author resolves all comments before merging (don't dismiss without discussion)
- No self-merges, ever

## Testing Requirements

| Type | Minimum coverage |
|------|-----------------|
| New features | 80% line coverage |
| Bug fixes | Must include a regression test |
| Refactors | Existing tests must pass; coverage must not drop |

Run `pytest --cov=src --cov-report=term-missing` before pushing.

## Git Conventions

**Branch naming:**
```
feat/PAY-123-add-refund-partial
fix/PAY-456-duplicate-webhook
chore/PLT-789-bump-fastapi
```

**Commit messages** follow Conventional Commits:
```
feat(transactions): add partial refund support
fix(webhook): deduplicate events by idempotency key
docs(api): document refund endpoint error codes
```

**Never force-push to `main`.** Use `--force-with-lease` on your own branches only.

## Security Rules

1. **No secrets in code.** Use AWS Secrets Manager. Keys starting with `sk_`, `pk_`, passwords, and tokens will be rejected by the pre-commit hook.
2. **No logging of PII.** Do not log `email`, `phone`, `pan_number`, `account_number` in any log line. Use masked versions: `user_id` only.
3. **SQL queries must be parameterised.** String interpolation into SQL queries = instant PR rejection.
4. **All financial amounts in paise (smallest unit).** Never store floats for money.
5. **Validate all external inputs.** Use Pydantic models at every API boundary.

## Incident Response

Any engineer who discovers a production issue must:
1. Post in #incidents immediately with: what's broken, who's affected, severity
2. Severity levels:
   - **P0** — Payments failing or data loss. Wake up on-call now.
   - **P1** — Core feature degraded, workaround exists. Fix within 2 hours.
   - **P2** — Minor issue, no user impact. Fix in next sprint.

## Dependency Management

- Use `pip-compile` to generate deterministic `requirements.txt` from `requirements.in`
- Run `pip-compile --upgrade` monthly (Platform squad owns this)
- New dependencies must be approved in PR — justify why it's needed vs. stdlib

## Performance Budget

- P99 API response time < 300ms (enforced in Datadog monitors)
- Any endpoint exceeding this in staging blocks the deploy
- DB queries > 100ms must have an `EXPLAIN ANALYZE` comment showing index usage

## On-Call Rotation

Squads self-manage on-call. Minimum rotation size: 3 engineers.
New engineers join the rotation after 30 days.
On-call shift: 1 week, Monday 9am → Monday 9am IST.
Compensation: ₹2,000/week standby + ₹500/incident outside business hours.
