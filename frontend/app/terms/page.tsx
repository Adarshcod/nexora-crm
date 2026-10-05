import Link from "next/link"
import { NexoraLogo } from "@/components/brand/nexora-logo"

export const metadata = { title: "Terms of Service" }

export default function TermsPage() {
  return <LegalPage title="Terms of Service" effective="Template effective date: configure before launch">
    <p>These terms are an operational template for the Nexora CRM software. The seller must replace company identity, jurisdiction, payment, support, refund, and governing-law details and obtain qualified legal review before accepting customers.</p>
    <h2>Service and accounts</h2><p>Customers are responsible for account security, lawful data collection, administrator actions, and the accuracy of information submitted to the service. Access may be suspended for abuse, security risk, non-payment, or material breach.</p>
    <h2>Acceptable use</h2><p>Customers must not use the service for unlawful surveillance, unsolicited messaging, credential theft, malware, discrimination, or content that violates provider policies. WhatsApp, email, SMS, and telephony use must have the consent and notices required by applicable law.</p>
    <h2>Subscriptions</h2><p>Paid plans renew for the selected billing period until cancelled. Usage beyond plan limits may be blocked or require an upgrade. Taxes, refund terms, price changes, and trial conversion must be specified by the seller before launch.</p>
    <h2>Customer data</h2><p>Customers retain ownership of their data and instruct the service to process it to provide CRM functions. Export and delayed account-deletion controls are available to workspace owners. Backup retention and recovery objectives must be documented by the operator.</p>
    <h2>Availability and liability</h2><p>No service is failure-proof. Final warranties, uptime commitments, limitations of liability, indemnities, dispute rules, and termination consequences must be set by the seller’s lawyer for the markets in which the product is sold.</p>
  </LegalPage>
}

export function LegalPage({ title, effective, children }: { title: string; effective: string; children: React.ReactNode }) {
  return <main className="min-h-screen px-5 py-10"><article className="mx-auto max-w-3xl"><div className="flex items-center justify-between"><NexoraLogo /><Link href="/signup" className="text-sm font-semibold text-primary">Back to signup</Link></div><header className="mt-12 border-b pb-8"><p className="text-xs font-bold uppercase tracking-[0.2em] text-indigo-600">Nexora legal</p><h1 className="mt-3 text-4xl font-black tracking-tight">{title}</h1><p className="mt-2 text-sm text-slate-500">{effective}</p></header><div className="prose-legal py-8 text-sm leading-7 text-slate-600">{children}</div></article></main>
}
