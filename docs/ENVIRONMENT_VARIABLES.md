# Environment-variable reference

Copy `.env.example` to `.env`. Values in the example are intentionally blank. Never commit `.env`.

## Required for every installation

| Variable | Meaning | Local example |
|---|---|---|
| `SECRET_KEY` | Django signing secret; use a unique random value | generated value |
| `FIELD_ENCRYPTION_KEY` | Fernet-compatible key used to encrypt provider credentials | generated value |
| `DB_NAME` | PostgreSQL database name | `nexora_db` |
| `DB_USER` | PostgreSQL user | `nexora` |
| `DB_PASSWORD` | PostgreSQL password | strong random value |
| `DEBUG` | Detailed development errors | `True` locally; `False` in production |
| `ALLOWED_HOSTS` | Comma-separated API hostnames, without scheme | `localhost,127.0.0.1` |
| `CORS_ALLOWED_ORIGINS` | Exact browser origins allowed to call the API | `http://localhost:3000` |
| `CSRF_TRUSTED_ORIGINS` | Exact trusted origins, including scheme | `http://localhost:3000` |
| `SESSION_COOKIE_SECURE` | Send session cookies only over HTTPS | `False` locally; `True` in production |
| `CSRF_COOKIE_SECURE` | Send CSRF cookies only over HTTPS | `False` locally; `True` in production |
| `NEXT_PUBLIC_API_URL` | Browser-visible API origin; do not append `/api` | `http://localhost:8000` |
| `APP_PUBLIC_URL` | Public frontend origin used in reset/billing return links | `http://localhost:3000` |
| `API_PUBLIC_URL` | Public API origin used to build webhook URLs | `http://localhost:8000` |
| `TERMS_VERSION` | Identifier stored when a customer accepts terms | `2026-10` |
| `PRIVACY_VERSION` | Identifier stored when a customer accepts privacy terms | `2026-10` |

Generate keys with standard Python:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
python -c "import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"
```

Changing `FIELD_ENCRYPTION_KEY` without first re-encrypting saved provider credentials makes those credentials unreadable. Back it up in a proper secrets manager.

## Database, queue and security

| Variable | Purpose | Docker default |
|---|---|---|
| `DB_HOST` | PostgreSQL hostname | `db` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_CONN_MAX_AGE` | Reuse database connections for this many seconds | `60` |
| `CELERY_BROKER_URL` | Celery task queue | `redis://redis:6379/0` |
| `CELERY_RESULT_BACKEND` | Celery result store | `redis://redis:6379/1` |
| `CACHE_URL` | Django cache and API throttle store | `redis://redis:6379/2` |
| `CORS_ALLOW_ALL` | Allow every browser origin | always use `False` in production |
| `SECURE_SSL_REDIRECT` | Redirect API HTTP requests to HTTPS | `False` locally; `True` after proxy validation |

## Meta WhatsApp

Meta credentials can be entered per workspace by the owner under **Campaigns → Integration**. Environment values provide a server-level fallback, mainly for a single-tenant installation.

| Variable | Purpose |
|---|---|
| `META_ACCESS_TOKEN` | Permanent system-user access token |
| `META_APP_SECRET` | Meta application secret |
| `META_APP_ID` | Meta application ID |
| `META_WABA_ID` | WhatsApp Business Account ID |
| `META_PHONE_NUMBER_ID` | Sending phone-number ID, not the visible phone number |
| `META_GRAPH_API_VERSION` | Graph API version, for example `v26.0` |
| `META_WEBHOOK_VERIFY_TOKEN` | High-entropy value chosen by the operator |

Do not confuse the app secret, access token, verify token, WABA ID and phone-number ID. They are separate values.

## Website lead capture

The recommended multi-company configuration is the **Website lead capture** card under **Workspace & billing → Provider integrations**. The environment variables below are legacy/single-tenant fallbacks and operational alert defaults.

| Variable | Purpose |
|---|---|
| `WEBSITE_EVENTS_SHARED_SECRET` | HMAC signing secret |
| `WEBSITE_EVENT_ALLOWED_HOSTS` | Comma-separated website host allowlist |
| `WEBSITE_ALERT_PHONE` | Internal WhatsApp alert recipient |
| `WEBSITE_ALERT_TEMPLATE` | Approved alert template name |
| `WEBSITE_ALERT_LANGUAGE` | Template language such as `en_US` |
| `WEBSITE_EVENTS_ADMIN_URL` | CRM page linked in operational alerts |

## Billing, email and monitoring

| Variable | Purpose |
|---|---|
| `STRIPE_SECRET_KEY` | Stripe server secret key |
| `STRIPE_WEBHOOK_SECRET` | Stripe endpoint signing secret |
| `RESEND_API_KEY` | Resend server API key |
| `TRANSACTIONAL_EMAIL_FROM` | Verified sender, such as `Nexora <support@example.com>` |
| `SENTRY_DSN` | Optional backend Sentry project DSN |

Plan records also require Stripe Price IDs. Manage those through Django administration or a controlled data migration; never put Price IDs into source-code logic.

## Web push

| Variable | Purpose |
|---|---|
| `VAPID_PUBLIC_KEY` | Browser-visible public push key |
| `VAPID_PRIVATE_KEY` | Private signing key |
| `VAPID_ADMIN_EMAIL` | `mailto:` contact used in VAPID claims |

## Private file storage

Local Docker volumes are acceptable for evaluation, not for off-site recovery.

| Variable | Purpose |
|---|---|
| `USE_S3` | Set `True` to use S3-compatible storage |
| `AWS_ACCESS_KEY_ID` | Storage access key |
| `AWS_SECRET_ACCESS_KEY` | Storage secret key |
| `AWS_STORAGE_BUCKET_NAME` | Private bucket name |
| `AWS_S3_REGION_NAME` | Region, such as `ap-south-1` |
| `AWS_S3_ENDPOINT_URL` | Custom endpoint for R2/MinIO-compatible services |
| `AWS_S3_CUSTOM_DOMAIN` | Optional delivery hostname |

Use a private versioned bucket, narrow IAM permissions, encryption, lifecycle rules and a separately tested recovery process.

## Production example pattern

The following shows shapes, not usable secrets:

```dotenv
DEBUG=False
ALLOWED_HOSTS=api.crm.example.com
CORS_ALLOW_ALL=False
CORS_ALLOWED_ORIGINS=https://crm.example.com
CSRF_TRUSTED_ORIGINS=https://crm.example.com
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
NEXT_PUBLIC_API_URL=https://api.crm.example.com
APP_PUBLIC_URL=https://crm.example.com
API_PUBLIC_URL=https://api.crm.example.com
USE_S3=True
```

After changing server-side environment values, restart `api`, `worker` and `beat`. After changing `NEXT_PUBLIC_API_URL`, rebuild the frontend because it is a build-time public value.
