# Nexora CRM production checklist

## Required configuration

- Use a unique 64+ character Django `SECRET_KEY` and a separately generated Fernet `FIELD_ENCRYPTION_KEY`.
- Keep `.env` outside source control. Rotate any credential ever exposed to logs, screenshots, chat, or commits.
- Set `DEBUG=False`, exact `ALLOWED_HOSTS`, exact CORS/CSRF origins, HTTPS redirect, secure cookies, and trusted reverse-proxy headers.
- Configure `APP_PUBLIC_URL`, published `TERMS_VERSION` and `PRIVACY_VERSION`, transactional email, Sentry, and VAPID keys.
- Use managed PostgreSQL and Redis with authentication, private networking, encryption, monitoring, point-in-time recovery, and tested restore procedures.
- Set `USE_S3=True` with a private, versioned, lifecycle-managed S3/R2 bucket. Local Docker volumes are not off-site backups.

## Provider launch gates

- Stripe: live keys, mapped Price IDs, webhook signing secret, tax/refund policy, billing portal, failed-payment handling, and webhook replay tests.
- Meta: approved business/WABA, permanent system-user token, app secret, verify token, subscribed webhook, approved templates, consent evidence, and production send-rate review.
- Website: one high-entropy shared secret per workspace, exact HTTPS host allowlist, server-side timestamp/signature generation, retry with the same event ID, and no payment credentials in payloads.
- Resend: verified domain and sender, SPF/DKIM/DMARC, bounce/complaint operations, and reset-email delivery tests.
- Twilio: verified sender/caller, regulatory registrations, opt-out handling, geographic permissions, and spend/fraud controls.
- Google/Microsoft: reviewed OAuth consent app, minimal calendar scopes, refresh-token lifecycle, and revocation handling. Access tokens entered manually will expire; a buyer-facing OAuth authorization flow is still required for unattended long-term calendar use.

## Operations

- Run API, worker, and beat as separate supervised services. Alert on restart loops and Celery queue age.
- Monitor `/health/ready/`, HTTP 5xx, latency, database saturation, Redis availability, failed tasks, webhook rejection rates, billing status, message failures, and backup age.
- Send structured logs to a restricted centralized destination. Do not log credentials, message content, or raw lead payloads.
- Test a logical tenant restore and a full database disaster restore before launch and at a defined recurring interval.
- Define RPO/RTO, retention periods, support escalation, incident response, breach notification, account recovery, and key rotation.
- Run `python manage.py check --deploy`, backend tests, frontend lint/build, `pip-audit`, `npm audit`, container scanning, and an authenticated DAST scan in CI.

## Compliance

- Replace the included privacy/terms templates with lawyer-reviewed documents identifying the actual seller, jurisdiction, subprocessors, retention, transfers, refunds, service levels, and dispute rules.
- Publish a DPA, subprocessor list, cookie notice where required, data-subject request process, security contact, and acceptable-use policy.
- Confirm the lawful basis and consent rules for WhatsApp, email, SMS, and calls in every market served. Product toggles do not create legal consent.
- Confirm data residency, cross-border transfer, deletion, financial record, and child/minor requirements for the target customers.

## Mobile

Nexora ships as a responsive PWA with a web manifest, standalone display mode, branded icon, service worker, and push notification support. It can be installed from supported browsers. Native iOS/Android store distribution, background behavior validation, deep-link association, and store compliance are separate release projects.
