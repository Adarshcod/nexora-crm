# Nexora CRM

Nexora CRM is a private, multi-company customer relationship management platform. It helps a business collect website enquiries, manage leads, assign follow-ups, send consent-aware WhatsApp campaigns, automate approved WhatsApp templates, connect external providers, manage subscriptions, and control customer data.

This repository contains the complete application:

- `frontend/` — the website and installable mobile PWA
- `backend/` — the API, permissions, billing, integrations, automation and background jobs
- `docs/` — setup, operating, handover and legal documentation
- `docker-compose.yml` — the easiest supported way to run the complete system
- `.env.example` — blank configuration template; copy it to `.env` and fill your own values

## What a non-technical owner should know

Nexora has two user roles:

- **Superadmin / workspace owner:** controls company settings, administrators, billing, integrations, exports, backups, audit logs and account deletion.
- **Admin:** manages leads, reminders, campaigns, templates, automations and inbound messages inside the assigned company workspace.

There is no counsellor role. Every company has a separate workspace, and application queries are scoped to that workspace.

External services do not work until the owner supplies their own credentials. Nexora never ships with live Meta, Stripe, email, SMS, calling, calendar, storage or monitoring credentials.

## Main features

- Lead capture, assignment, notes, reminders, activities, imports and custom fields
- Dashboards, search, filters and tenant-scoped data exports
- Meta WhatsApp Cloud API connection and webhook processing
- Create and synchronize Meta templates from the CRM frontend
- Manual and scheduled WhatsApp campaigns for consented contacts
- Automations for a new lead, lead status change or website lead capture
- Signed website lead ingestion with replay and duplicate protection
- Stripe plans, checkout, billing portal, webhooks and usage limits
- Password reset through Resend transactional email
- Email, SMS, telephone and calendar provider adapters
- White-label name, colour, logo URL and custom-domain settings
- Audit trail, backups, verified merge restore and delayed account deletion
- Structured logs, request IDs, health/readiness endpoints and optional Sentry reporting
- Responsive installable PWA for supported desktop and mobile browsers

## Fastest local setup

1. Install Docker Desktop and Git.
2. Clone the private repository.
3. Copy `.env.example` to `.env`.
4. Fill the required values described in [Environment variables](docs/ENVIRONMENT_VARIABLES.md).
5. In the repository folder, run:

   ```bash
   docker compose up --build -d
   ```

6. Create the first owner account:

   ```bash
   docker compose exec api python manage.py createsuperadmin --email owner@example.com --password "replace-with-a-long-password" --company "Your Company" --workspace-slug your-company
   ```

7. Open `http://localhost:3000` and sign in.

For Windows commands, production values and troubleshooting, follow the [complete setup guide](docs/SETUP_GUIDE.md).

## Configure WhatsApp

After the system is running:

1. Sign in as the workspace owner.
2. Open **Campaigns → Integration**.
3. Enter all Meta credentials in the owner-only form and save them.
4. Copy the displayed webhook URL to the Meta developer dashboard.
5. Use the same verify token in Meta and Nexora.
6. Click **Test connection**, then **Subscribe app to WABA**.
7. Open **Templates**, submit or synchronize a template, and wait for Meta approval.
8. Record WhatsApp consent on leads before sending.
9. Open **Automations**, choose an approved text template, trigger and delay, then enable the rule.

Read [WhatsApp and automation setup](docs/WHATSAPP_AUTOMATION_SETUP.md) before connecting a live number.

## Documentation

Start with the [documentation index](docs/README.md). Important guides include:

- [Complete setup guide](docs/SETUP_GUIDE.md)
- [Environment variables](docs/ENVIRONMENT_VARIABLES.md)
- [Owner and administrator guide](docs/USER_GUIDE.md)
- [WhatsApp and automation setup](docs/WHATSAPP_AUTOMATION_SETUP.md)
- [Website lead integration](docs/WEBSITE_LEADS.md)
- [Architecture and API map](docs/ARCHITECTURE.md)
- [Operations and production deployment](docs/OPERATIONS_GUIDE.md)
- [Buyer handover checklist](docs/BUYER_HANDOVER.md)
- [Verified engineering audit](docs/AUDIT_REPORT.md)

## Verification commands

GitHub Actions runs the backend, frontend and Compose checks on every push and pull request. The same core checks can be run manually:

```bash
docker compose exec api python manage.py check --deploy
docker compose exec api python manage.py makemigrations --check --dry-run
docker compose exec api python manage.py test
docker compose config --quiet
```

For frontend source validation, run `npm ci`, `npm run lint` and `npm run build` inside `frontend/` or in an equivalent CI job.

The project was last audited with 30 passing backend tests, a successful frontend lint and production build, a clean production npm dependency audit, a clean Python dependency audit, and valid Docker Compose configuration. See [AUDIT_REPORT.md](docs/AUDIT_REPORT.md) for the boundary of that verification.

## License and ownership

Nexora CRM is proprietary software, not an open-source project. See [LICENSE.md](LICENSE.md). A buyer does not receive ownership merely by receiving a repository copy or paying an invoice; the parties should sign an agreement that clearly identifies the transferred rights and deliverables.

Prepared templates are available under [`docs/legal/`](docs/legal/): a commercial source-code licence, an intellectual-property assignment agreement, a software sale and handover schedule, and a third-party software notice.

These are drafting aids, not legal advice. Replace every bracketed field and have a qualified lawyer review the signed agreement for the seller's and buyer's jurisdictions.

## Important launch boundary

The repository is production-oriented, but code alone is not a launched SaaS business. Before accepting customers, complete DNS/TLS, live provider approvals, payment and refund policies, verified sending domains, OAuth applications, off-site storage, database recovery drills, monitoring destinations, legal review, penetration/load testing and real-device acceptance testing. The mobile deliverable is a PWA, not an App Store or Play Store native binary.
