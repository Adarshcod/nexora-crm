"use client"

import { useState } from "react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Activity, Pause, Play, Plus, Trash2, Workflow } from "lucide-react"
import toast from "react-hot-toast"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { createAutomation, deleteAutomation, getAutomations, getAutomationRuns, updateAutomation } from "@/lib/api/automations"
import type { WATemplate } from "@/lib/types/template"

const statuses = ["new", "attempted", "connected", "hot", "warm", "demo_scheduled", "demo_done", "admitted", "not_interested", "lost"]

export function AutomationManager({ templates }: { templates: WATemplate[] }) {
  const client = useQueryClient()
  const [name, setName] = useState("")
  const [trigger, setTrigger] = useState<"lead_created" | "lead_status_changed" | "website_lead_captured">("lead_created")
  const [template, setTemplate] = useState("")
  const [triggerStatus, setTriggerStatus] = useState("")
  const [delay, setDelay] = useState("0")
  const rules = useQuery({ queryKey: ["automations"], queryFn: getAutomations })
  const runs = useQuery({ queryKey: ["automation-runs"], queryFn: getAutomationRuns, refetchInterval: 30_000 })
  const refresh = () => client.invalidateQueries({ queryKey: ["automations"] })
  const create = useMutation({
    mutationFn: () => createAutomation({ name, trigger, template: Number(template), trigger_status: trigger === "lead_status_changed" ? triggerStatus : "", lead_source: "", delay_minutes: Number(delay), is_active: true }),
    onSuccess: () => { toast.success("Automation created"); setName(""); refresh() },
    onError: () => toast.error("Automation could not be created. Check the template and trigger."),
  })
  const toggle = useMutation({ mutationFn: ({ id, active }: { id: number; active: boolean }) => updateAutomation(id, { is_active: active }), onSuccess: refresh })
  const remove = useMutation({ mutationFn: deleteAutomation, onSuccess: () => { toast.success("Automation removed"); refresh() } })
  const approved = templates.filter((item) => item.status === "APPROVED" && item.is_active && item.header_type === "NONE")

  return <div className="grid gap-6 xl:grid-cols-[0.85fr_1.15fr]">
    <section className="surface-panel rounded-3xl p-6">
      <div className="flex items-center gap-3"><div className="rounded-2xl bg-indigo-100 p-3 text-indigo-700"><Workflow className="h-5 w-5" /></div><div><h2 className="text-xl font-bold">New automation</h2><p className="text-sm text-slate-500">Only consented leads receive approved Meta templates.</p></div></div>
      <div className="mt-6 space-y-4">
        <div><Label htmlFor="rule-name">Rule name</Label><Input id="rule-name" value={name} onChange={(event) => setName(event.target.value)} className="mt-2 h-10" placeholder="Welcome new website leads" /></div>
        <div><Label>Trigger</Label><Select value={trigger} onValueChange={(value) => setTrigger(value as typeof trigger)}><SelectTrigger className="mt-2 w-full"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="lead_created">Lead created</SelectItem><SelectItem value="lead_status_changed">Lead status changed</SelectItem><SelectItem value="website_lead_captured">Website lead captured</SelectItem></SelectContent></Select></div>
        {trigger === "lead_status_changed" && <div><Label>Target status</Label><Select value={triggerStatus} onValueChange={setTriggerStatus}><SelectTrigger className="mt-2 w-full"><SelectValue placeholder="Choose status" /></SelectTrigger><SelectContent>{statuses.map((status) => <SelectItem key={status} value={status}>{status.replaceAll("_", " ")}</SelectItem>)}</SelectContent></Select></div>}
        <div><Label>Approved text template</Label><Select value={template} onValueChange={setTemplate}><SelectTrigger className="mt-2 w-full"><SelectValue placeholder="Choose template" /></SelectTrigger><SelectContent>{approved.map((item) => <SelectItem key={item.id} value={String(item.id)}>{item.display_name}</SelectItem>)}</SelectContent></Select>{approved.length === 0 && <p className="mt-2 text-xs text-amber-700">Sync or approve a text-only Meta template first.</p>}</div>
        <div><Label htmlFor="delay">Delay in minutes</Label><Input id="delay" type="number" min="0" max="43200" value={delay} onChange={(event) => setDelay(event.target.value)} className="mt-2 h-10" /></div>
        <Button className="h-10 w-full" disabled={!name || !template || (trigger === "lead_status_changed" && !triggerStatus) || create.isPending} onClick={() => create.mutate()}><Plus />Create automation</Button>
      </div>
    </section>
    <div className="space-y-6">
      <section className="surface-panel rounded-3xl p-6"><h2 className="text-xl font-bold">Active rules</h2><div className="mt-4 space-y-3">{rules.data?.map((rule) => <article key={rule.id} className="rounded-2xl border bg-white p-4"><div className="flex flex-wrap items-start justify-between gap-3"><div><p className="font-semibold">{rule.name}</p><p className="mt-1 text-xs text-slate-500">{rule.trigger.replaceAll("_", " ")} · {rule.template_name} · {rule.delay_minutes}m delay</p></div><div className="flex gap-2"><Button size="sm" variant="outline" onClick={() => toggle.mutate({ id: rule.id, active: !rule.is_active })}>{rule.is_active ? <Pause /> : <Play />}{rule.is_active ? "Pause" : "Enable"}</Button><Button size="icon" variant="destructive" aria-label="Delete automation" onClick={() => remove.mutate(rule.id)}><Trash2 /></Button></div></div><div className="mt-4 grid grid-cols-3 gap-2 text-center text-xs"><span className="rounded-xl bg-slate-50 p-2">{rule.run_count} runs</span><span className="rounded-xl bg-emerald-50 p-2 text-emerald-700">{rule.sent_count} sent</span><span className="rounded-xl bg-red-50 p-2 text-red-700">{rule.failed_count} failed</span></div></article>)}{!rules.isLoading && !rules.data?.length && <p className="rounded-2xl border border-dashed p-8 text-center text-sm text-slate-500">No automation rules yet.</p>}</div></section>
      <section className="surface-panel rounded-3xl p-6"><div className="flex items-center gap-2"><Activity className="h-5 w-5 text-indigo-600"/><h2 className="text-xl font-bold">Recent runs</h2></div><div className="mt-4 divide-y">{runs.data?.slice(0, 10).map((run) => <div key={run.id} className="flex items-center justify-between gap-3 py-3 text-sm"><div><p className="font-medium">{run.lead_name || run.phone}</p><p className="text-xs text-slate-500">{run.rule_name}{run.error_reason ? ` · ${run.error_reason}` : ""}</p></div><span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium">{run.status}</span></div>)}</div></section>
    </div>
  </div>
}
