# Software sale and handover schedule — template

Attach this schedule to the controlling IP Assignment or Commercial Source-Code Licence dated `[DATE]`.

## Parties and transaction

- Seller/licensor: `[LEGAL NAME]`
- Buyer/licensee: `[LEGAL NAME]`
- Transaction model: `[IP ASSIGNMENT / COMMERCIAL LICENCE]`
- Effective time: `[DATE, TIME, TIME ZONE]`
- Price and payment milestones: `[DETAILS]`

## Release identification

- Product: Nexora CRM
- Private repository: `[OWNER/REPOSITORY]`
- Default branch: `[BRANCH]`
- Full commit SHA: `[40-CHARACTER SHA]`
- Release tag: `[TAG]`
- Source archive filename: `[FILE]`
- Archive SHA-256: `[HASH]`
- Database migration head(s): `[VALUES]`

## Included deliverables

- backend and frontend source code
- database migrations
- Dockerfiles and Compose configuration
- blank environment template
- setup, integration, operations and user documentation
- tests and audit report
- Nexora logo/artwork specifically listed: `[FILES]`
- CI/CD or deployment configuration specifically listed: `[FILES]`
- agreed support materials: `[LIST]`

## Excluded deliverables

- live `.env` files, credentials, tokens and signing/encryption keys
- customer/lead/message data and database snapshots
- seller/provider accounts unless a provider-approved transfer is listed
- domains, phone numbers, trademarks and social accounts unless expressly listed
- third-party ownership; dependencies remain under their original terms
- native Android/iOS binaries
- full OAuth refresh workflow for calendar providers
- infrastructure or managed operations not expressly listed

## Required seller actions

- `[ ]` grant/transfer repository access
- `[ ]` provide immutable archive and checksum
- `[ ]` provide dependency/SBOM and third-party notices
- `[ ]` disclose contributors and chain of title
- `[ ]` deliver documentation and known-issues/audit report
- `[ ]` remove seller/customer secrets and data
- `[ ]` provide agreed knowledge-transfer sessions
- `[ ]` sign IP assignment or licence

## Required buyer actions

- `[ ]` create buyer-controlled infrastructure and provider accounts
- `[ ]` create/rotate all secrets
- `[ ]` replace legal documents, branding and contacts
- `[ ]` configure DNS/TLS and webhook endpoints
- `[ ]` complete provider approvals
- `[ ]` run acceptance and recovery tests
- `[ ]` accept deliverables or issue a detailed rejection by `[DATE]`

## Acceptance tests

Record environment and evidence for:

- application starts; health/readiness pass
- owner/admin login and password reset
- two-tenant isolation test
- lead CRUD, imports, reminders and custom fields
- signed website event accepted and invalid signature rejected
- Meta test connection, template sync, one test campaign and one automation
- Stripe test-mode checkout/webhook if included
- Resend/Twilio/calendar test if included
- export and backup download
- isolated restore test
- frontend desktop/mobile/PWA test
- automated test/lint/build results

## Known exceptions

Attach `docs/AUDIT_REPORT.md` and list negotiated open items: `[LIST OR NONE]`.

## Handover and access removal

Handover channel: `[SECURE METHOD]`. Buyer confirms no production secret is stored in Git. Seller access removal/support access terms: `[DETAILS]`.

## Acceptance

Seller representative/signature/date: ____________________

Buyer representative/signature/date: ____________________

Accepted with exceptions: `[NONE / ATTACHED LIST]`
