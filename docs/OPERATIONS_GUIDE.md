# Operations and production deployment

## Deployment model

Run at least these services independently:

- Next.js frontend
- Django/Gunicorn API
- Celery worker
- Celery beat scheduler (one active scheduler only)
- PostgreSQL
- Redis
- private object storage
- HTTPS reverse proxy/load balancer

The included Docker Compose file is a reproducible starting point. For a commercial service, use managed or professionally operated data services and a deployment platform appropriate to the expected load.

## Release procedure

1. Review changes and dependency advisories.
2. Require the repository's GitHub Actions workflow to pass for the exact commit.
3. Back up database and object storage.
4. Build immutable frontend/backend images from an exact commit.
5. Run backend tests, migration drift check, frontend lint/build and dependency audits.
6. Deploy to staging with production-like settings.
7. Run smoke tests for login, lead CRUD, tenant isolation, exports, provider callbacks and background jobs.
8. Apply database migrations once.
9. Deploy API/worker/beat/frontend.
10. Check readiness and logs.
11. Monitor error rate, queue age and provider webhooks during rollout.
12. Record release commit, image digests, migration state and rollback decision.

## Required monitoring

Alert on:

- `/health/ready/` failure
- HTTP 5xx and sustained latency
- API/worker/beat restarts
- Celery queue age and failed tasks
- PostgreSQL connection/disk/replication health
- Redis availability and memory pressure
- rejected Meta/Stripe/website signatures
- WhatsApp failures and quality/rate-limit warnings
- failed Stripe webhooks or past-due subscriptions
- password-reset delivery failures
- last successful backup age and restore-test age
- S3 access failures and capacity/lifecycle problems

Do not log raw access tokens, provider secrets, reset tokens, full lead payloads or message bodies unless a documented incident process specifically requires limited capture.

## Backups and recovery

Use three separate protections:

1. Nexora tenant logical backups for customer-level portability.
2. PostgreSQL snapshots/point-in-time recovery for full database incidents.
3. Versioned off-site object-storage backups for files and generated archives.

Define recovery point objective (RPO) and recovery time objective (RTO). Perform scheduled restore drills in an isolated environment and record evidence. A backup that has never been restored is not proven.

## Secret rotation

- Store deployment secrets in a secrets manager, not Git.
- Rotate provider tokens on staff/vendor changes and suspected exposure.
- Rotate `SECRET_KEY` only with an application-session impact plan.
- Rotating `FIELD_ENCRYPTION_KEY` requires decrypting and re-encrypting all stored integration secrets. Do not simply replace it.
- Rotate website HMAC secrets with a coordinated cutover; otherwise events will be rejected.

## Incident response

Maintain owner contacts and an escalation path. At minimum:

1. Triage and contain.
2. Preserve relevant logs/audit evidence.
3. Revoke exposed credentials.
4. Determine affected tenants/data and time window.
5. Restore service safely.
6. Follow contractual and jurisdiction-specific notification duties.
7. Document root cause and corrective actions.

## Data retention and deletion

Define retention periods for leads, messages, inbound payloads, exports, backups, audit logs and billing records. Account deletion has a 14-day cancellation window, but external providers, centralized logs and infrastructure snapshots require their own deletion/retention workflows.

## Scaling notes

- Increase API workers based on measured latency/CPU, not guesswork.
- Scale Celery workers separately by queue load.
- Keep only one beat scheduler unless using a leader-election design.
- Use Redis/PostgreSQL capacity alerts and connection limits.
- Review Meta throughput/quality limits before raising Nexora send limits.
- Load-test with synthetic data in staging; never use customer data for uncontrolled tests.

## Minimum acceptance test after deployment

- Owner/admin login and refresh-token rotation
- Two test tenants cannot access each other's objects
- Lead create/update/search, note and reminder
- Website signed event accepted; bad signature rejected
- WhatsApp connection/template sync/manual send/automation on test recipient
- Stripe signed webhook in test mode
- Password-reset email delivery
- Integration connection tests
- Export, backup, download and isolated restore drill
- Audit entry contains actor and request ID
- PWA loads on target desktop/mobile browsers

Complete [PRODUCTION_CHECKLIST.md](PRODUCTION_CHECKLIST.md) for provider and compliance gates.
