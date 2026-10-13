# Owner and administrator guide

## Roles

### Workspace owner (superadmin)

The owner can use every operational screen and can additionally create/deactivate admins, change branding, manage plans and provider credentials, review audit logs, export data, create/restore backups, and schedule account deletion.

### Administrator

An admin can operate leads, imports, custom fields, reminders, campaigns, templates, automations, inbound messages and website-event actions. An admin cannot create other users or access owner-only commercial/compliance controls.

## Sign in and password recovery

- Sign in at `/login`.
- Use **Forgot password** to request a reset link.
- For privacy, the request screen gives the same response whether the email exists or not.
- Reset delivery requires Resend and the Celery worker.
- The first owner can create admins under **Admin access**. Use temporary passwords securely and require recipients to change them through password recovery.

## Overview

The overview shows workspace lead metrics, conversion stages and upcoming work. Figures are scoped to the signed-in user's workspace.

## Leads

Use **Leads** to search, filter, create and update contacts. A lead includes contact details, source, status, course/city information, assignment, WhatsApp opt-in evidence, notes, reminders, activities and custom fields.

Good practice:

- Use international phone numbers where possible.
- Record WhatsApp opt-in only after receiving valid consent.
- Do not overwrite lead source when a later interaction arrives.
- Use notes for useful business context, not passwords, payment-card information or highly sensitive data.
- Mark reminders complete rather than deleting business history.

## Data imports

Use **Data imports** for supported spreadsheet-based bulk ingestion. Test with a small file first. Review duplicates and field mappings before importing a production list. Imported contacts do not automatically have WhatsApp consent.

## Custom fields

Use **Custom fields** to add workspace-specific lead information. Choose names and data types before collecting data; changing meaning later can make reporting inconsistent.

## Messaging workspace

The **Messaging** area contains:

- **Campaigns:** history and delivery results.
- **Create:** build an immediate or scheduled campaign.
- **Templates:** submit templates to Meta, synchronize provider status and map variables.
- **Automations:** create trigger-based messaging rules and review runs.
- **Inbound:** view recorded inbound WhatsApp messages.
- **Website leads:** review signed website events and required actions.
- **Integration:** owner credentials, connection testing, WABA subscription and safety limits.

Read [WhatsApp and automation setup](WHATSAPP_AUTOMATION_SETUP.md) before sending.

## Admin access

Only the owner sees this page.

- **Add admin:** creates an operational administrator in the same workspace.
- **Edit:** changes name/email, not role.
- **Deactivate:** prevents future login without deleting historical attribution.
- The owner role cannot be delegated from the frontend.

## Workspace and billing

Only the owner sees this page.

### Workspace identity

Set the company name, legal name, support email, customer-facing brand, primary colour, logo URL and custom domain. A custom-domain value is configuration metadata; DNS and TLS still require infrastructure work.

### Plan usage and billing

Usage cards show consumption against limits. Stripe checkout and the billing portal work only after live/test Stripe configuration and Price IDs are added. The operator remains responsible for taxes, invoices, refunds and failed-payment support.

### Provider integrations

Configuration is ordinary JSON; secrets are separate JSON and are encrypted at rest. Saving blank secret JSON is not a credential test. Click **Test live** after saving.

Examples:

```json
// Resend configuration
{"from_email":"Nexora <support@example.com>"}

// Resend secrets
{"api_key":"re_..."}

// Twilio configuration
{"from_number":"+15551234567"}

// Twilio secrets
{"account_sid":"AC...","auth_token":"..."}

// Calendar configuration
{"calendar_id":"primary"}

// Calendar secrets
{"access_token":"..."}
```

Manually entered Google/Microsoft access tokens expire. A production buyer should add a proper OAuth authorization and refresh-token lifecycle.

### Exports and backups

- Data exports are portable tenant archives and expire after seven days.
- Manual/automatic backups include supported tenant business data.
- Restore is a checksum-verified merge, not a full database rollback.
- Restored automations are disabled and messaging history is not replayed.
- Production still requires PostgreSQL point-in-time recovery and object-storage backup.

### Audit trail

Audit records show recent mutations with actor, method, path, request ID and source IP where available. Restrict access and define a retention policy.

### Account deletion

The owner must type the exact workspace name. Deletion is scheduled with a 14-day cancellation window. Export data first. Billed workspaces are not deleted unless subscription cancellation succeeds.

## Install the PWA

On a supported browser, use **Install app** or **Add to Home Screen**. The PWA is the mobile deliverable. It does not include native Android/iOS store binaries, and background behavior depends on browser/OS support.

## Daily operating checklist

1. Review failed reminders, campaigns, automations and provider errors.
2. Review new website leads and required actions.
3. Check plan/daily messaging usage.
4. Investigate unexpected audit events.
5. Confirm the latest scheduled backup completed.
6. Never share credentials in notes, screenshots or support chats.
