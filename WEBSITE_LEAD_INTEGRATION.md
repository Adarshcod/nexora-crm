# Nexora website lead integration

Nexora accepts signed website events at `POST /api/integrations/website-leads/`.
Set `WEBSITE_EVENTS_SHARED_SECRET` and list trusted domains in
`WEBSITE_EVENT_ALLOWED_HOSTS` before enabling the endpoint.

Send these headers:

- `X-Nexora-Event-ID`: a unique 8–128 character event identifier.
- `X-Nexora-Timestamp`: current Unix timestamp in seconds.
- `X-Nexora-Signature`: `v1=` followed by a lowercase HMAC-SHA256 digest.

Calculate the digest over `timestamp + "." + event_id + "." + raw_request_body`
using `WEBSITE_EVENTS_SHARED_SECRET`. Nexora rejects stale requests, duplicate IDs
with different payloads, bodies above 64 KiB, untrusted source domains, and
credential/payment-card fields.

Example body:

```json
{
  "schema_version": "1.0",
  "source": "marketing-site",
  "source_url": "https://www.example.com/contact",
  "event_id": "lead-20261004-0001",
  "event_type": "contact_enquiry",
  "occurred_at": "2026-10-04T12:00:00Z",
  "contact": {
    "name": "Example Lead",
    "email": "lead@example.com",
    "phone": "+919876543210"
  },
  "details": {
    "message": "Please contact me about the enterprise plan."
  }
}
```
