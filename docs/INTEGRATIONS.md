# Integration API

All authenticated integration endpoints require a workspace superadmin. Secrets are encrypted with `FIELD_ENCRYPTION_KEY`, write-only, and never returned.

## Provider connection shape

`POST /api/integrations/`

```json
{
  "provider": "twilio_sms",
  "is_enabled": true,
  "configuration": { "from_number": "+15551234567" },
  "secrets": { "account_sid": "...", "auth_token": "..." }
}
```

- `website_leads`: configuration `allowed_hosts` (array); secret `shared_secret`
- `resend`: configuration `from_email`; secret `api_key`
- `twilio_sms` / `twilio_voice`: configuration `from_number`; secrets `account_sid`, `auth_token`
- `google_calendar`: configuration `calendar_id` (optional); secret `access_token`
- `microsoft_calendar`: configuration `calendar_id` (optional); secret `access_token`

Use `POST /api/integrations/<id>/test/` for a live provider validation. Use `POST /api/integrations/<id>/execute/` for the actions below.

## Action payloads

Resend email:

```json
{ "to": "customer@example.com", "subject": "Follow-up", "html": "<p>Hello</p>" }
```

Twilio SMS:

```json
{ "to": "+15551234567", "body": "Your appointment is confirmed." }
```

Twilio voice:

```json
{ "to": "+15551234567", "twiml": "<Response><Say>Hello</Say></Response>" }
```

Google or Microsoft calendar:

```json
{
  "title": "Product demo",
  "description": "Nexora CRM demo",
  "start": "2026-10-12T10:00:00+05:30",
  "end": "2026-10-12T10:30:00+05:30",
  "time_zone": "Asia/Kolkata",
  "attendee": "customer@example.com"
}
```

Provider APIs can accept a request and later fail asynchronously. Production workflows must process provider delivery/status webhooks where the provider supports them.
