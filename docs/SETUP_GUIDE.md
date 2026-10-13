# Complete setup guide

This guide assumes the reader can copy files and run commands but is not a software developer.

## 1. What you need

- A Windows, macOS or Linux computer/server with at least 4 CPU cores, 8 GB RAM and 20 GB free disk space for a small installation.
- Docker Desktop on Windows/macOS, or Docker Engine plus the Compose plugin on Linux.
- Git and a modern browser.
- For production: a domain, HTTPS reverse proxy, managed PostgreSQL/Redis, private object storage and provider accounts.

Check the tools:

```bash
docker --version
docker compose version
git --version
```

## 2. Download the private repository

```bash
git clone https://github.com/Adarshcod/nexora-crm.git
cd nexora-crm
```

GitHub may ask you to sign in because the repository is private.

## 3. Create the environment file

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

Open `.env` in a text editor. Never commit it, email it, paste it into support tickets or send it to a buyer without rotating every secret.

Generate two independent secrets:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
python -c "import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"
```

- Put the first output in `SECRET_KEY`.
- Put the second output in `FIELD_ENCRYPTION_KEY`.
- Set a strong value for `DB_PASSWORD`.

For a local first run, also set:

```dotenv
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:3000
CSRF_TRUSTED_ORIGINS=http://localhost:3000
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
NEXT_PUBLIC_API_URL=http://localhost:8000
APP_PUBLIC_URL=http://localhost:3000
API_PUBLIC_URL=http://localhost:8000
TERMS_VERSION=2026-10
PRIVACY_VERSION=2026-10
```

Keep provider fields blank until you are ready to connect them. See [Environment variables](ENVIRONMENT_VARIABLES.md).

## 4. Start Nexora

```bash
docker compose up --build -d
```

The first build can take several minutes. Check status:

```bash
docker compose ps
docker compose logs --tail=100 api
docker compose logs --tail=100 frontend
```

Expected local addresses:

- Application: `http://localhost:3000`
- API health: `http://localhost:8000/health/`
- Dependency readiness: `http://localhost:8000/health/ready/`
- Django administration: `http://localhost:8000/admin/`

`/health/ready/` should report both database and cache as available.

## 5. Create the first workspace owner

```bash
docker compose exec api python manage.py createsuperadmin --email owner@example.com --password "use-at-least-12-characters" --company "Example Company" --workspace-slug example-company
```

Replace all example values. The slug uses lowercase letters, numbers and hyphens and becomes part of public callback URLs.

Alternatively, open `http://localhost:3000/signup`. Public signup requires `TERMS_VERSION`, `PRIVACY_VERSION` and at least one public plan.

## 6. First sign-in checklist

1. Sign in at `/login`.
2. Open **Workspace & billing**.
3. Enter legal name, support email, brand name, colour and logo URL.
4. Create administrator accounts from the user-management screen.
5. Configure website leads and communication providers as required.
6. Follow [WhatsApp and automation setup](WHATSAPP_AUTOMATION_SETUP.md).
7. Create a manual backup and download it.
8. Review the audit log after making a change.

## 7. Stop, restart or update

Stop without deleting data:

```bash
docker compose stop
```

Start again:

```bash
docker compose start
```

Apply a repository update:

```bash
git pull
docker compose up --build -d
```

Do not run `docker compose down -v` unless you intentionally want to delete local database, Redis and file volumes.

## 8. Back up before changes

The CRM backup button creates a tenant-level logical archive. A production operator must also back up PostgreSQL and object storage. Before upgrading:

1. Create and download a tenant backup.
2. Take a database snapshot.
3. Back up the private object-storage bucket.
4. Save the current Git commit ID and deployment configuration.
5. Test recovery in a separate environment.

## 9. Common problems

### The application does not open

Run `docker compose ps`. Every service should be running. Then inspect `docker compose logs --tail=200 SERVICE`, replacing `SERVICE` with `api`, `frontend`, `worker`, `beat`, `db` or `redis`.

### The API redirects forever in local development

Set `SECURE_SSL_REDIRECT=False` locally. Production must use HTTPS and normally sets it to `True` behind a correctly configured proxy.

### Login works but pages show network errors

Check `NEXT_PUBLIC_API_URL`. It is compiled into the frontend image, so rebuild the frontend after changing it.

### Password-reset email does not arrive

Configure Resend, verify the sending domain, set `RESEND_API_KEY` and `TRANSACTIONAL_EMAIL_FROM`, then restart `api`, `worker` and `beat`.

### WhatsApp connection fails

Verify all six Meta values, the Graph API version, phone ownership, app permissions and WABA subscription. See the dedicated WhatsApp guide.

### A background action never finishes

Check `worker` and `beat`. Exports, backups, password-reset delivery, scheduled campaigns and delayed automations depend on Celery.

## 10. Production deployment

Do not expose the development ports directly to the public internet. Put Nexora behind an HTTPS reverse proxy or managed platform. Use exact allowed hosts/origins, managed data services, private object storage, centralized logs, alerting and tested restore procedures. Complete [Operations guide](OPERATIONS_GUIDE.md) and [Production checklist](PRODUCTION_CHECKLIST.md) before accepting customers.
