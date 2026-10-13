# Architecture and API map

## System shape

```text
Browser / installed PWA
        |
        v
Next.js frontend (port 3000)
        |
        v
Django REST API (port 8000) ---> PostgreSQL
        |                    ---> Redis cache/throttling
        |
        +--> Celery worker/beat ---> Meta, Stripe, Resend, Twilio, calendars
        |
        +--> private local volume or S3-compatible object storage
```

In production, put frontend and API behind HTTPS. `APP_PUBLIC_URL` is the frontend origin; `API_PUBLIC_URL` is the API/webhook origin.

## Tenant isolation

`Organization` is the tenant root. Users, leads, campaigns, messages, integrations, automations, website events, audits, exports and backups belong to an organization. API querysets use `request.user.organization`, and serializers reject cross-workspace relations. Public provider callbacks resolve a workspace from a slug and then validate that workspace's signature/secret.

Application scoping is one security layer. Production should also use database credentials with minimal permissions, backups, tests and monitoring.

## Authentication and permissions

- JWT access token: 30 minutes.
- JWT refresh token: 7 days, rotated and blacklisted after use.
- Public endpoints: health, plan list, onboarding, password reset, signed provider callbacks.
- Owner-only: user management, workspace/commercial settings, integrations, audit logs, exports/backups and deletion.
- Admin-or-owner: leads, custom fields, imports, reminders, campaigns, templates, automation and operational event screens.

## Main API groups

All authenticated calls use `Authorization: Bearer ACCESS_TOKEN`.

| Area | Base endpoints |
|---|---|
| Authentication | `/api/token/`, `/api/token/refresh/` |
| Password reset | `/api/password-reset/request/`, `/api/password-reset/confirm/` |
| Onboarding/plans | `/api/onboarding/register/`, `/api/plans/` |
| Users | `/api/users/`, `/api/users/me/`, `/api/users/assignees/` |
| Leads | `/api/leads/`, nested notes/reminders/activities, dashboard/import/custom fields |
| WhatsApp | `/api/whatsapp/config/`, `/api/whatsapp/connection/`, `/api/templates/`, `/api/campaigns/` |
| Automation | `/api/automations/`, `/api/automation-runs/` |
| Website events | `/api/website-events/`, signed workspace callback |
| Workspace/billing | `/api/organization/`, `/api/billing/checkout/`, `/api/billing/portal/` |
| Governance | `/api/audit-logs/`, `/api/data-exports/`, `/api/backups/`, `/api/account-deletion/` |
| Integrations | `/api/integrations/` plus `test` and `execute` actions |

DRF routers provide normal list/create/detail/update/delete routes where the viewset permits them. Read-only viewsets do not expose mutations.

## Public callbacks

- Meta: `GET/POST /api/whatsapp/webhook/<workspace_slug>/`
- Website leads: `POST /api/integrations/website-leads/<workspace_slug>/`
- Stripe: `POST /api/webhooks/stripe/`
- Liveness: `GET /health/`
- Dependency readiness: `GET /health/ready/`

## Background jobs

Celery worker executes jobs; Celery beat schedules recurring work:

- reminder checks: every minute
- scheduled WhatsApp campaigns: every minute
- due automation runs: every minute
- website-alert retries: every five minutes
- tenant backups: daily
- expired archive cleanup: daily
- account-deletion processing: hourly
- trial suspension: hourly

Running the API without worker and beat leaves several features queued or unscheduled.

## Data governance

- Provider secrets are encrypted with Fernet using `FIELD_ENCRYPTION_KEY`.
- Exports and backups are tenant-scoped and expire.
- Backups include SHA-256 checksums; restore performs a controlled merge.
- Mutation audit middleware records request identifiers and actor context.
- Sentry integration disables default PII transmission.
- Local media is suitable for development; production should use private S3-compatible storage.

## Known design boundaries

- Calendar connections accept access tokens but do not yet provide a full buyer-facing OAuth refresh flow.
- WhatsApp automations use text-only approved templates.
- Backups are logical tenant archives, not complete infrastructure disaster recovery.
- The PWA is not a native app-store application.
- Provider delivery can fail after an API accepts a request; status webhooks and operational monitoring remain necessary.
