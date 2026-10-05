import { LegalPage } from "@/app/terms/page"

export const metadata = { title: "Privacy Policy" }

export default function PrivacyPage() {
  return <LegalPage title="Privacy Policy" effective="Template effective date: configure before launch">
    <p>This privacy notice is a product template, not a completed legal policy. The operator must add its identity, contact information, jurisdictions, vendors, retention schedule, lawful bases, and regulator-specific disclosures before launch.</p>
    <h2>Information processed</h2><p>Nexora can process account details, customer and lead records, communication preferences, website enquiry payloads, campaign metadata, integration configuration, billing references, audit events, device information, and support correspondence.</p>
    <h2>Why information is used</h2><p>Information is used to provide and secure the CRM, authenticate users, route consented communications, administer subscriptions, maintain audit evidence, provide support, detect abuse, and meet legal obligations.</p>
    <h2>Sharing and subprocessors</h2><p>Data may be sent to providers deliberately connected by a workspace owner, such as Meta, Stripe, email, SMS, telephony, calendar, storage, monitoring, and hosting providers. The operator must publish its actual subprocessor list and international transfer safeguards.</p>
    <h2>Retention and control</h2><p>Workspace owners can request data exports and schedule account deletion. Operational backups and legally required records may follow separate documented retention periods. Individuals may have access, correction, deletion, restriction, portability, or objection rights depending on applicable law.</p>
    <h2>Security and contact</h2><p>The product supports tenant isolation, encrypted integration secrets, audit trails, signed webhooks, and access controls. The operator must publish a security contact, breach-response process, DPA, cookie notice where relevant, and verified retention and incident procedures.</p>
  </LegalPage>
}
