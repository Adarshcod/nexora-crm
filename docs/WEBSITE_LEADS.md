# Website lead integration

Nexora accepts enquiries and transaction-completion events from an external website. The website must sign every request on its server. Never place the shared secret in browser JavaScript.

## Configure the workspace

1. Sign in as the workspace owner.
2. Open **Workspace & billing → Provider integrations**.
3. Find **Website lead capture**.
4. Enter configuration JSON: `{"allowed_hosts":["example.com","www.example.com"]}`.
5. Enter secret JSON: `{"shared_secret":"replace-with-a-long-random-secret"}`.
6. Save and click **Test live**. This checks configuration; it does not submit a lead.

Generate a secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

## Endpoint and signature

```text
POST https://API-DOMAIN/api/integrations/website-leads/WORKSPACE-SLUG/
Content-Type: application/json
```

Required headers:

- `X-Nexora-Event-ID`: unique 8–128 character identifier.
- `X-Nexora-Timestamp`: current Unix time in seconds.
- `X-Nexora-Signature`: `v1=` plus lowercase HMAC-SHA256.

Sign `timestamp + "." + event_id + "." + exact_raw_request_body`. The header event ID must match the body. Nexora accepts a five-minute clock window and a maximum 64 KiB body.

## Example body

```json
{
  "schema_version": "1.0",
  "source": "example.com",
  "source_url": "https://www.example.com/contact",
  "event_id": "contact-20261013-0001",
  "event_type": "contact_enquiry",
  "reference_id": "contact-form-0001",
  "occurred_at": "2026-10-13T10:00:00Z",
  "contact": {
    "name": "Example Lead",
    "email": "lead@example.com",
    "phone": "9876543210",
    "city": "Delhi"
  },
  "whatsapp_consent": {
    "opted_in": true,
    "source": "contact_form_checkbox",
    "captured_at": "2026-10-13T10:00:00Z"
  },
  "details": {
    "message": "Please contact me about the enterprise plan.",
    "required_action": "Call within one business day"
  }
}
```

Omit `whatsapp_consent` unless the website captured affirmative messaging consent.

## Server-side Node.js example

```js
import crypto from "node:crypto";

const endpoint = "https://api.example.com/api/integrations/website-leads/example-company/";
const secret = process.env.NEXORA_WEBSITE_SECRET;
const eventId = `contact-${Date.now()}`;
const timestamp = Math.floor(Date.now() / 1000).toString();
const payload = {
  schema_version: "1.0",
  source: "example.com",
  source_url: "https://example.com/contact",
  event_id: eventId,
  event_type: "contact_enquiry",
  occurred_at: new Date().toISOString(),
  contact: { name: "Example Lead", email: "lead@example.com", phone: "9876543210" },
  details: { message: "Please call me" }
};
const body = JSON.stringify(payload);
const signature = crypto.createHmac("sha256", secret)
  .update(`${timestamp}.${eventId}.${body}`)
  .digest("hex");

const response = await fetch(endpoint, {
  method: "POST",
  headers: {
    "content-type": "application/json",
    "x-nexora-event-id": eventId,
    "x-nexora-timestamp": timestamp,
    "x-nexora-signature": `v1=${signature}`
  },
  body
});
if (!response.ok) throw new Error(`Nexora rejected event: ${response.status}`);
```

Retry network failures with the same event ID and exact body. A safe duplicate returns `200`; reusing an ID for another body returns `409`.

## Supported event types

- `contact_enquiry`
- `membership_enquiry`, `membership_registration`, `membership_payment_confirmed`
- `course_enquiry`, `course_registration`, `course_payment_confirmed`
- `competition_sponsor_enquiry`, `competition_volunteer_registration`, `competition_registration`, `competition_payment_confirmed`
- `store_question`, `store_enquiry`, `store_purchase_confirmed`

Payment/purchase-confirmed events require `details.payment_id`. Do not send card numbers, CVV/CVC, OTPs, passwords, access tokens or secrets.

## After acceptance

Nexora finds or creates a tenant-owned lead, attaches an activity, shows the event under **Campaigns → Website leads**, and may queue enabled alerts/automations. Operators can mark the required action pending, in progress, completed or dismissed. Existing curated lead fields and the original acquisition source are preserved.
