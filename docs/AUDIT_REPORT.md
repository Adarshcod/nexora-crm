# Final engineering audit

Audit date: 2026-10-05

## Verified

- Django model and deployment checks: pass
- Migration drift check: pass
- Backend suite: 30 tests pass
- Explicit tests cover tenant list/detail isolation, foreign-object rejection, website signature validation and deduplication, automation consent and idempotency, onboarding legal evidence, password-reset enumeration resistance, tenant-scoped backups, and signed Stripe updates
- Frontend ESLint: pass with zero warnings
- Next.js 16.3.8 optimized production build and all 19 routes: pass
- npm production dependency audit: 0 known vulnerabilities
- Python requirements audit: 0 known vulnerabilities
- Docker Compose configuration validation: pass
- Tenant ownership is non-null in the final schema and legacy records are backfilled before constraints are tightened
- Meta, Stripe, and website callbacks validate provider/workspace signatures
- Integration secrets are write-only and encrypted at rest
- Refresh tokens rotate and are blacklisted; API throttling uses the shared Redis cache

## Designed safeguards

- Workspace-scoped querysets and cross-tenant serializer checks
- Consent gate for WhatsApp campaign and automation sends
- Per-workspace/daily and plan/monthly message limits; plan user, lead, and storage limits
- Idempotency constraints scoped by workspace
- Request IDs, audit mutation records, structured logs, optional Sentry reporting, and dependency readiness checks
- Export expiry, checksum-backed backup archives, controlled merge restore, and 14-day account-deletion cancellation
- Account deletion will not delete a billed tenant until Stripe cancellation succeeds

## External acceptance still required

- No live Meta, Stripe, Resend, Twilio, Google, Microsoft, Sentry, S3/R2, DNS, or TLS credentials were supplied, so real-provider and real-domain end-to-end tests cannot be completed in this repository audit.
- Legal templates are explicitly not legal approval.
- Full database point-in-time recovery and off-site restore drills require the buyer's infrastructure.
- The mobile deliverable is an installable PWA; native store applications are not included.
- Long-lived Google/Microsoft calendar use needs a proper OAuth authorization/refresh flow for each buyer rather than manually entered short-lived access tokens.
- The full development-tool audit currently reports upstream high-severity advisories through ESLint/`eslint-config-next` transitive parsers. These packages are development-only and are not copied into the multi-stage production image; the runtime audit is clean. Track and upgrade them when patched compatible releases are available.
- A production launch should still include container/SBOM scanning, authenticated penetration testing, load testing against the target infrastructure, real-device acceptance testing, and operational alert drills.
