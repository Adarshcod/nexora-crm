# Nexora CRM

Nexora CRM is a multi-company CRM SaaS product for lead operations, consent-aware messaging, website capture, administrator workflows, billing, data governance, and white-label workspaces. It is an independent repository with no source remote or company credentials.

## Included product areas

- Strict tenant ownership at the database and API layers
- Superadmin-owned workspaces and administrator accounts; no counsellor role
- Leads, assignments, reminders, notes, activities, custom fields, imports, dashboards, and exports
- Meta WhatsApp Cloud API connection, frontend template management, campaigns, inbound messages, delivery webhooks, and event-driven automations
- HMAC-signed website lead capture with replay protection, host allowlists, payload limits, and deduplication
- Stripe subscription checkout, billing portal, signed webhooks, plans, and usage limits
- Customer onboarding, legal-version acceptance evidence, password reset, and Resend transactional email
- Audit logs, logical tenant exports, automatic/manual backups, checksum-verified merge restore, and delayed account deletion
- Configurable email, SMS, telephony, Google Calendar, and Microsoft Calendar provider actions
- White-label brand settings and responsive installable PWA mobile experience
- Structured logs, request IDs, readiness checks, optional Sentry reporting, Redis throttling, and JWT refresh-token blacklisting

## Stack

- Next.js 16.3 / React 19 / Tailwind CSS 4 / shadcn/ui
- Django 4.2 / Django REST Framework / Simple JWT
- PostgreSQL 16 / Redis 7 / Celery worker and beat
- Stripe, Meta Graph API, Resend, Twilio, Google Calendar, Microsoft Graph, Sentry, and S3-compatible storage adapters

## Local installation

1. Copy `.env.example` to `.env`. Values are intentionally blank; the buyer must supply them.
2. Generate independent secrets. `FIELD_ENCRYPTION_KEY` must be a Fernet key, for example:

   ```bash
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

3. Set at minimum `SECRET_KEY`, `FIELD_ENCRYPTION_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `ALLOWED_HOSTS`, `NEXT_PUBLIC_API_URL`, `APP_PUBLIC_URL`, `TERMS_VERSION`, and `PRIVACY_VERSION`.
4. Start the stack:

   ```bash
   docker compose up --build -d
   ```

5. Use public `/signup` onboarding, or create a self-hosted owner:

   ```bash
   docker compose exec api python manage.py createsuperadmin \
     --email owner@example.com \
     --password "a-long-unique-password" \
     --company "Example Company" \
     --workspace-slug example-company
   ```

6. Open the frontend URL and configure billing, brand, integrations, and data controls under **Workspace & billing**.

## Public callback endpoints

- Meta webhook: `POST /api/whatsapp/webhook/<workspace_slug>/`
- Website capture: `POST /api/integrations/website-leads/<workspace_slug>/`
- Stripe webhook: `POST /api/webhooks/stripe/`
- Health: `GET /health/`
- Dependency readiness: `GET /health/ready/`

Public callbacks require their provider signatures. Workspace slugs route events; secrets remain encrypted and are never returned by the API.

## Verification

```bash
cd backend
python manage.py check --deploy
python manage.py makemigrations --check --dry-run
python manage.py test

cd ../frontend
npm run lint
npm run build
npm audit --omit=dev

docker compose config --quiet
```

See [Production checklist](docs/PRODUCTION_CHECKLIST.md), [integration API](docs/INTEGRATIONS.md), and [audit report](docs/AUDIT_REPORT.md).

## Honest launch boundary

The repository is production-oriented, but code alone cannot make a sellable service legally or operationally complete. Before taking paying customers, the operator must complete real-domain TLS/DNS, Stripe and Meta approval, verified sending identities and OAuth apps, S3-compatible off-site storage, database snapshots, restore drills, alert destinations, incident response, legal review, a DPA/subprocessor list, jurisdiction-specific privacy/telemarketing analysis, and a real-device/browser acceptance test. The included mobile deliverable is a PWA, not an App Store/Play Store native binary.
