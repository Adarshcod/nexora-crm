"use client"

import { useState } from "react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { ArchiveRestore, Building2, CreditCard, Download, FileClock, Gauge, Link2, Paintbrush, RefreshCw, Trash2 } from "lucide-react"
import toast from "react-hot-toast"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useAuthStore } from "@/lib/store/auth"
import { cancelAccountDeletion, createBackup, createExport, downloadJob, getAuditLog, getBackups, getConnections, getExports, getPlans, getWorkspace, openBillingPortal, requestAccountDeletion, restoreBackup, saveConnection, startCheckout, testConnection, updateWorkspace, type Connection } from "@/lib/api/saas"

const providers = [
  ["website_leads", "Website lead capture", "Allowed hosts and a shared signing secret"],
  ["resend", "Transactional email", "Resend API key and verified sender"],
  ["twilio_sms", "SMS", "Twilio Account SID, auth token, and sender"],
  ["twilio_voice", "Telephony", "Twilio Account SID, auth token, and caller number"],
  ["google_calendar", "Google Calendar", "OAuth client credentials and calendar ID"],
  ["microsoft_calendar", "Microsoft Calendar", "Microsoft Entra app credentials and calendar ID"],
] as const

export default function WorkspaceSettingsPage() {
  const user = useAuthStore((state) => state.user)
  if (user?.role !== "superadmin") return <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-amber-900">Only the workspace owner can manage commercial and compliance settings.</div>
  return <WorkspaceConsole />
}

function WorkspaceConsole() {
  const client = useQueryClient()
  const workspace = useQuery({ queryKey: ["workspace"], queryFn: getWorkspace })
  const plans = useQuery({ queryKey: ["plans"], queryFn: getPlans })
  const connections = useQuery({ queryKey: ["connections"], queryFn: getConnections })
  const exportsQuery = useQuery({ queryKey: ["exports"], queryFn: getExports, refetchInterval: 15_000 })
  const backups = useQuery({ queryKey: ["backups"], queryFn: getBackups, refetchInterval: 15_000 })
  const audit = useQuery({ queryKey: ["audit-log"], queryFn: getAuditLog })
  const refresh = (key: string) => client.invalidateQueries({ queryKey: [key] })
  const [deleteText, setDeleteText] = useState("")
  const patchWorkspace = useMutation({ mutationFn: updateWorkspace, onSuccess: () => { toast.success("Workspace updated"); refresh("workspace") } })
  const exportMutation = useMutation({ mutationFn: createExport, onSuccess: () => { toast.success("Export queued"); refresh("exports") } })
  const backupMutation = useMutation({ mutationFn: createBackup, onSuccess: () => { toast.success("Backup queued"); refresh("backups") } })

  if (workspace.isLoading || !workspace.data) return <div className="rounded-3xl border bg-white p-8 text-sm text-slate-500">Loading workspace controls…</div>
  const item = workspace.data

  return <div className="space-y-7 pb-10">
    <header className="overflow-hidden rounded-3xl bg-[#10142f] p-7 text-white shadow-xl sm:p-9"><p className="text-xs font-bold uppercase tracking-[0.22em] text-cyan-300">Owner control center</p><h1 className="mt-3 text-3xl font-black sm:text-4xl">Workspace, billing & compliance</h1><p className="mt-2 max-w-3xl text-sm leading-6 text-slate-300">Configure the customer-facing brand, commercial plan, external providers, data lifecycle, and administrative evidence from one place.</p></header>

    <section className="grid gap-5 lg:grid-cols-3">
      <Panel icon={Building2} title="Workspace identity" subtitle={`Workspace: ${item.slug}`} className="lg:col-span-2">
        <WorkspaceForm workspace={item} onSave={(data) => patchWorkspace.mutate(data)} pending={patchWorkspace.isPending} />
      </Panel>
      <Panel icon={Gauge} title="Plan usage" subtitle={`${item.plan.name} · ${item.status}`}>
        <div className="space-y-4">{Object.entries(item.usage).map(([key, usage]) => <div key={key}><div className="mb-1 flex justify-between text-xs"><span className="capitalize text-slate-600">{key.replaceAll("_", " ")}</span><span className="font-semibold">{usage.used.toLocaleString()} / {usage.limit.toLocaleString()}</span></div><div className="h-2 overflow-hidden rounded-full bg-slate-100"><div className="h-full rounded-full bg-indigo-500" style={{ width: `${Math.min((usage.used / Math.max(usage.limit, 1)) * 100, 100)}%` }} /></div></div>)}</div>
      </Panel>
    </section>

    <Panel icon={CreditCard} title="Subscription billing" subtitle="Secure hosted checkout and self-service invoices through Stripe">
      <div className="grid gap-4 md:grid-cols-3">{plans.data?.map((plan) => <article key={plan.id} className={`rounded-2xl border p-5 ${plan.id === item.plan.id ? "border-indigo-300 bg-indigo-50/60" : "bg-white"}`}><p className="text-sm font-bold">{plan.name}</p><p className="mt-2 text-3xl font-black">{plan.currency} {Number(plan.monthly_price).toLocaleString()}<span className="text-xs font-medium text-slate-500"> / month</span></p><ul className="mt-4 space-y-1 text-xs text-slate-600">{plan.features.map((feature) => <li key={feature}>✓ {feature}</li>)}</ul><Button className="mt-5 w-full" variant={plan.id === item.plan.id ? "outline" : "default"} disabled={plan.id === item.plan.id} onClick={async () => { try { const data = await startCheckout(plan.id); window.location.assign(data.url) } catch { toast.error("Stripe is not configured for this installation.") } }}>{plan.id === item.plan.id ? "Current plan" : "Choose plan"}</Button></article>)}</div>
      <Button variant="outline" className="mt-4" onClick={async () => { try { const data = await openBillingPortal(); window.location.assign(data.url) } catch { toast.error("No Stripe customer is connected yet.") } }}>Manage invoices & payment method</Button>
    </Panel>

    <Panel icon={Link2} title="Provider integrations" subtitle="Secrets are encrypted at rest and are never returned to the browser">
      <div className="grid gap-4 lg:grid-cols-2">{providers.map(([provider, title, description]) => <ConnectionCard key={provider} provider={provider} title={title} description={description} connection={connections.data?.find((entry) => entry.provider === provider)} onSaved={() => refresh("connections")} />)}</div>
    </Panel>

    <section className="grid gap-5 xl:grid-cols-2">
      <Panel icon={Download} title="Data exports" subtitle="Portable tenant-scoped archives expire after seven days">
        <Button onClick={() => exportMutation.mutate()} disabled={exportMutation.isPending}>Create export</Button><JobList jobs={exportsQuery.data ?? []} kind="data-exports" />
      </Panel>
      <Panel icon={ArchiveRestore} title="Backups & restore" subtitle="Checksum-verified merge restores; messaging history is never replayed">
        <Button onClick={() => backupMutation.mutate()} disabled={backupMutation.isPending}>Create backup</Button><JobList jobs={backups.data ?? []} kind="backups" onRestore={async (id) => { await restoreBackup(id); toast.success("Restore queued") }} />
      </Panel>
    </section>

    <Panel icon={FileClock} title="Audit trail" subtitle="Recent owner and administrator mutations, request IDs, and source IPs">
      <div className="overflow-x-auto"><table className="w-full min-w-[760px] text-left text-sm"><thead className="text-xs uppercase tracking-wide text-slate-400"><tr><th className="pb-3">Time</th><th className="pb-3">Actor</th><th className="pb-3">Action</th><th className="pb-3">Endpoint</th><th className="pb-3">Request ID</th></tr></thead><tbody className="divide-y">{audit.data?.slice(0, 25).map((entry) => <tr key={entry.id}><td className="py-3 text-xs text-slate-500">{new Date(entry.created_at).toLocaleString()}</td><td className="py-3">{entry.actor_email || "System"}</td><td className="py-3 font-medium">{entry.action}</td><td className="py-3 font-mono text-xs">{entry.method} {entry.path}</td><td className="py-3 font-mono text-[11px] text-slate-400">{entry.request_id}</td></tr>)}</tbody></table></div>
    </Panel>

    <Panel icon={Trash2} title="Account deletion" subtitle="A 14-day cancellation window prevents accidental permanent deletion" danger>
      <p className="text-sm text-slate-600">Export your data first. After the scheduled date, the workspace and tenant-owned records are permanently removed.</p><div className="mt-4 flex flex-col gap-3 sm:flex-row"><Input value={deleteText} onChange={(event) => setDeleteText(event.target.value)} placeholder={`Type “${item.name}”`} /><Button variant="destructive" disabled={deleteText !== item.name} onClick={async () => { await requestAccountDeletion(deleteText); toast.success("Deletion scheduled with a 14-day cancellation window") }}>Schedule deletion</Button><Button variant="outline" onClick={async () => { await cancelAccountDeletion(); toast.success("Pending deletion cancelled") }}>Cancel pending deletion</Button></div>
    </Panel>
  </div>
}

function Panel({ icon: Icon, title, subtitle, children, className = "", danger = false }: { icon: typeof Building2; title: string; subtitle: string; children: React.ReactNode; className?: string; danger?: boolean }) {
  return <section className={`surface-panel rounded-3xl p-6 ${danger ? "border-red-200" : ""} ${className}`}><div className="mb-5 flex items-center gap-3"><div className={`rounded-2xl p-3 ${danger ? "bg-red-50 text-red-600" : "bg-indigo-50 text-indigo-700"}`}><Icon className="h-5 w-5" /></div><div><h2 className="text-xl font-bold">{title}</h2><p className="text-xs text-slate-500">{subtitle}</p></div></div>{children}</section>
}

function WorkspaceForm({ workspace, onSave, pending }: { workspace: Awaited<ReturnType<typeof getWorkspace>>; onSave: (data: Partial<Awaited<ReturnType<typeof getWorkspace>>>) => void; pending: boolean }) {
  const [form, setForm] = useState({ name: workspace.name, legal_name: workspace.legal_name, support_email: workspace.support_email, brand_name: workspace.brand_name, primary_color: workspace.primary_color, logo_url: workspace.logo_url, custom_domain: workspace.custom_domain, onboarding_completed: workspace.onboarding_completed })
  return <div><div className="grid gap-4 sm:grid-cols-2">{([ ["name", "Company name"], ["legal_name", "Legal name"], ["support_email", "Support email"], ["brand_name", "Customer-facing brand"], ["primary_color", "Primary color"], ["logo_url", "Logo URL"], ["custom_domain", "Custom domain"] ] as const).map(([key, label]) => <div key={key}><Label htmlFor={key}>{label}</Label><Input id={key} className="mt-2" value={String(form[key])} onChange={(event) => setForm({ ...form, [key]: event.target.value })} /></div>)}</div><Button className="mt-5" disabled={pending} onClick={() => onSave({ ...form, onboarding_completed: true })}><Paintbrush />Save brand & workspace</Button></div>
}

function ConnectionCard({ provider, title, description, connection, onSaved }: { provider: string; title: string; description: string; connection?: Connection; onSaved: () => void }) {
  const [secret, setSecret] = useState("")
  const [config, setConfig] = useState("")
  const save = useMutation({ mutationFn: () => {
    let configuration: Record<string, unknown> = connection?.configuration ?? {}
    let secrets: Record<string, string> | undefined
    try {
      if (config.trim()) configuration = JSON.parse(config)
      if (secret.trim()) secrets = JSON.parse(secret)
    } catch {
      throw new Error("Configuration and secrets must be valid JSON objects.")
    }
    return saveConnection({ id: connection?.id, provider, is_enabled: true, configuration, ...(secrets ? { secrets } : {}) })
  }, onSuccess: () => { toast.success(`${title} saved`); setSecret(""); onSaved() }, onError: (error) => toast.error(error instanceof Error ? error.message : "Integration could not be saved") })
  return <article className="rounded-2xl border bg-white p-5"><div className="flex items-start justify-between gap-3"><div><h3 className="font-bold">{title}</h3><p className="mt-1 text-xs leading-5 text-slate-500">{description}</p></div><span className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${connection?.is_enabled ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-500"}`}>{connection?.is_enabled ? "Enabled" : "Not configured"}</span></div><div className="mt-4 grid gap-2"><Input placeholder='Configuration JSON, e.g. {"from_number":"+1555…"}' value={config} onChange={(event) => setConfig(event.target.value)} /><Input type="password" autoComplete="new-password" placeholder={connection?.secrets_configured ? "Secret JSON configured — enter only to replace" : 'Secret JSON, e.g. {"api_key":"…"}'} value={secret} onChange={(event) => setSecret(event.target.value)} /></div><div className="mt-3 flex gap-2"><Button size="sm" onClick={() => save.mutate()} disabled={save.isPending}>Save</Button>{connection && <Button size="sm" variant="outline" onClick={async () => { try { await testConnection(connection.id); toast.success("Live provider test passed") } catch { toast.error("Live provider test failed") } }}><RefreshCw />Test live</Button>}</div></article>
}

function JobList({ jobs, kind, onRestore }: { jobs: Awaited<ReturnType<typeof getExports>>; kind: "data-exports" | "backups"; onRestore?: (id: number) => Promise<void> }) {
  return <div className="mt-4 space-y-2">{jobs.slice(0, 6).map((job) => <div key={job.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-white p-3 text-xs"><div><p className="font-semibold capitalize">{job.kind || kind.replace("-", " ")} · {job.status}</p><p className="mt-1 text-slate-400">{new Date(job.created_at).toLocaleString()} {job.size_bytes ? `· ${Math.ceil(job.size_bytes / 1024)} KB` : ""}</p></div><div className="flex gap-2">{job.status === "done" && <Button size="sm" variant="outline" onClick={() => downloadJob(kind, job.id)}><Download />Download</Button>}{onRestore && job.status === "done" && <Button size="sm" variant="outline" onClick={() => onRestore(job.id)}><ArchiveRestore />Restore</Button>}</div></div>)}</div>
}
