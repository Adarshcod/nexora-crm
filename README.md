# Nexora CRM

Nexora is a self-hosted CRM for lead capture, qualification, assignment,
follow-ups, imports, reporting, and administrator-controlled Meta messaging.
It is a new repository with no source remotes, company secrets, local data, or
automation microservice copied from the reference system.

## Stack

- Next.js 16 / React 19 / Tailwind CSS 4 / shadcn/ui
- Django 4.2 / Django REST Framework / Simple JWT
- PostgreSQL 16, Redis 7, Celery worker and beat
- Direct Meta Graph API integration configured through the CRM frontend

## Run locally with Docker

1. Copy `.env.example` to `.env` and replace `SECRET_KEY` and `DB_PASSWORD`.
2. Run `docker compose up --build`.
3. Create the first superadmin:

   ```bash
   docker compose exec api python manage.py createsuperadmin --email you@example.com --password "a-long-unique-password"
   ```

4. Open `http://localhost:3000` and sign in.

Meta credentials are optional for basic CRM use. If enabled, configure the
variables documented in `.env.example`, expose
`/api/whatsapp/webhook/` over HTTPS, and use the same verify token in Meta.

## Roles

- `superadmin`: creates/deactivates admins and has full workspace access.
- `admin`: manages leads, imports, fields, campaigns, templates, and follow-ups.

Only these two roles exist. API-based user creation always creates an admin;
superadmin accounts can only be created through the server command.

## Production notes

Use unique secrets, HTTPS, a reverse proxy, managed backups, external object
storage for multi-instance deployments, centralized logging, monitoring, and a
real email/password recovery flow before selling access to customers. The code
is deployment-ready, but production operations and compliance remain the
operator's responsibility.
