# Buyer handover checklist

Use this checklist with the signed sale/licence agreement. Repository access by itself is not a complete transfer.

## 1. Define the transaction

Choose one model in writing:

- **IP assignment:** ownership of identified seller-created rights transfers to the buyer after the agreed conditions/payment.
- **Commercial licence:** seller retains ownership and grants the buyer defined use, modification, deployment and resale rights.

Do not sign both templates unchanged. A lawyer should select and reconcile the correct model.

## 2. Identify the exact deliverable

Record:

- repository: `Adarshcod/nexora-crm`
- branch and full commit SHA
- release date/version
- included source, migrations, documentation, artwork and configuration templates
- excluded credentials, customer data, domains, provider accounts and third-party services
- known limitations from `docs/AUDIT_REPORT.md`
- agreed defects, warranties, support period and acceptance tests

Attach a repository archive and SHA-256 checksum to the signed schedule if required.

## 3. Seller evidence

The seller should provide or disclose:

- contributor/contractor list and their signed IP assignments
- list of any pre-existing or third-party code/assets
- dependency manifests and third-party licence report/SBOM
- confirmation that company/customer confidential material was removed
- test and audit reports
- trademark/domain status for “Nexora CRM”
- any liens, prior licences, exclusivity promises or disputes affecting the software

Do not promise clean title if any contributor's rights are uncertain.

## 4. Technical handover

- Transfer or grant repository access according to the agreement.
- Transfer issue tracker, release tags and CI/CD configuration if included.
- Buyer creates new hosting, database, Redis, storage and monitoring accounts.
- Buyer creates its own Meta, Stripe, Resend, Twilio, Google/Microsoft and Sentry credentials.
- Rotate every secret used during testing.
- Replace seller domains, email addresses, privacy/terms and support contacts.
- Replace copyright/license placeholders.
- Run migrations and acceptance tests in buyer-controlled staging.
- Test backup and restore.
- Remove seller access after buyer acceptance, unless support access is contracted.

Provider accounts and phone numbers may have their own non-transfer rules. Obtain provider approval rather than assuming an account can be sold.

## 5. Business and compliance handover

- signed assignment or licence and sale schedule
- invoice/payment evidence and effective transfer time
- applicable tax treatment
- buyer privacy policy, terms, DPA, subprocessor list and acceptable-use policy
- security and incident contacts
- retention/deletion policy
- messaging consent process and template ownership
- support/SLA and end date
- governing law and dispute process

## 6. Acceptance certificate

After testing, both parties can sign a short certificate containing:

```text
Seller: [LEGAL NAME]
Buyer: [LEGAL NAME]
Agreement date: [DATE]
Repository and commit: [OWNER/REPO] at [FULL SHA]
Acceptance environment: [URL/DESCRIPTION]
Tests completed: [ATTACHED SCHEDULE]
Open exceptions: [NONE OR LIST]
Accepted at: [DATE AND TIME WITH TIME ZONE]
Seller signature/name/title: ____________________
Buyer signature/name/title: _____________________
```

## 7. Final repository actions

- Protect the default branch and require reviewed pull requests.
- Enable MFA and least-privilege repository access.
- Configure secret scanning and dependency alerts.
- Create a signed release tag matching the transfer schedule.
- Preserve the signed agreements outside GitHub.
- Keep a read-only transaction archive for the legally required period.
