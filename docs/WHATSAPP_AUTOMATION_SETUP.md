# WhatsApp and automation setup

This guide connects one Nexora workspace to one Meta WhatsApp Business Account (WABA). Meta changes dashboard labels periodically, but the required identifiers remain the same.

## Before you begin

You need a Meta Business Portfolio, a Meta developer app with WhatsApp, a WABA and sending number, management permission, an HTTPS public API URL, and documented recipient permission to receive WhatsApp messages.

Do not use a personal short-lived developer token in production. Create a least-privileged system user, grant only the required WhatsApp assets/permissions, and rotate or revoke it during handover.

## Values Nexora requires

| Nexora field | Where it comes from |
|---|---|
| Meta App ID | Meta app dashboard |
| Meta App Secret | Meta app settings; treat as a secret |
| Permanent system-user token | Meta business settings/system user |
| WhatsApp Business Account ID | WhatsApp account/API setup |
| Phone Number ID | API identifier for the sending number |
| Webhook verify token | A long random value chosen by the operator |
| Graph API version | Supported version chosen for the deployment |

The phone-number ID is not the visible phone number. The verify token is not the app secret. Generate a verify token with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

## Connect Meta from the CRM

1. Sign in as the workspace **superadmin**.
2. Open **Campaigns → Integration**.
3. Under **Owner-only Meta credentials**, enter all six credentials and the Graph API version.
4. Click **Save Meta credentials**. Existing secrets are replaced as one encrypted set; blank fields cannot be saved.
5. Confirm the connection panel reports the values as configured.
6. Click **Test connection**.
7. Click **Subscribe app to WABA**.
8. Set a conservative daily and per-second limit, then enable sending only after the test passes.

Secrets are encrypted with `FIELD_ENCRYPTION_KEY` and are never returned to the browser. Only the workspace owner can replace them. Back up the encryption key separately.

## Configure the Meta webhook

The CRM displays the workspace-specific callback URL:

```text
https://API-DOMAIN/api/whatsapp/webhook/WORKSPACE-SLUG/
```

In the Meta app's WhatsApp webhook configuration:

1. Paste the callback URL.
2. Paste the exact webhook verify token saved in Nexora.
3. Complete verification.
4. Subscribe the app/WABA to message events and message-status updates required by the app.
5. Send a test inbound message and confirm it appears under **Campaigns → Inbound**.

Nexora validates verification tokens and signed POST callbacks. A wrong `API_PUBLIC_URL`, reverse-proxy route or verify token prevents verification.

## Create a template from Nexora

1. Open **Campaigns → Templates**.
2. Enter an internal display name.
3. Enter a lowercase Meta name containing letters, numbers and underscores.
4. Select Marketing or Utility. Authentication templates use Meta-managed formats and must be created in Meta, then synchronized.
5. Select language.
6. For a media header, upload a review sample of the correct type.
7. Write the body with sequential placeholders: `{{1}}`, `{{2}}`, and so on.
8. Map every placeholder to name, phone, email, course, city, status or source.
9. Supply an example for every placeholder.
10. Submit to Meta, then use **Sync from Meta** until the status is `APPROVED`.

Meta—not Nexora—approves, pauses or rejects templates.

## Send a campaign

1. Make sure every selected lead has a valid phone number and recorded WhatsApp opt-in.
2. Open **Campaigns → Create**.
3. Choose an active approved template.
4. Select leads or audience filters.
5. Attach media if the approved template requires it.
6. Send now or choose a schedule.
7. Review delivery states on the campaign and message logs.

Nexora applies workspace daily limits, subscription monthly limits, consent checks and idempotency controls. Provider acceptance does not guarantee delivery; later webhook states are authoritative.

## Create an automation

Open **Campaigns → Automations** and choose:

- **Lead created:** runs when a lead is created.
- **Lead status changed:** runs when the lead reaches the selected status.
- **Website lead captured:** runs after an accepted signed website event.

Then give the rule a unique name, choose an approved active text-only template, choose the target status when applicable, set a delay from 0 minutes to 30 days, create the rule, and test it with one consented lead. Inspect **Recent runs** for queued, processing, sent, skipped or failed results.

An automation is skipped when consent or required contact data is missing. Each rule/event combination is idempotent.

## Website enquiry alerts

Website events can trigger operational WhatsApp alerts and automation rules. Configure website signing under **Workspace & billing → Provider integrations**, then set the alert phone/template and enable website enquiry alerts in the WhatsApp integration. The alert template must already be approved by Meta.

## Safe test plan

1. Use a Meta test number or an internal test number.
2. Create one test lead with explicit opt-in.
3. Verify connection and webhook.
4. Create or sync one Utility template.
5. Send one manual message and confirm status updates.
6. Reply to the number and check the inbound screen.
7. Create a zero-delay automation and trigger it once.
8. Pause it and confirm new events do not queue sends.
9. Review audit logs and provider usage.

## Troubleshooting

- **Not configured:** re-enter the complete credential set as owner.
- **Invalid OAuth token:** issue a system-user token with the correct assets and permissions.
- **Webhook verification fails:** compare callback URL, workspace slug and verify token; confirm HTTPS reaches the API.
- **Template missing:** synchronize from Meta and check the WABA ID.
- **Automation has no templates:** it accepts only active, approved, text-only templates with complete mappings.
- **Lead skipped:** confirm opt-in, phone format and plan/daily limits.
- **Queued forever:** inspect Celery worker/beat logs and Redis readiness.
- **Status never updates:** confirm Meta webhook subscriptions and app-secret configuration.

Use Meta's current official Cloud API documentation as the authority for permissions, supported Graph versions, rate and quality limits, and template policies. Those rules change independently of this repository.
