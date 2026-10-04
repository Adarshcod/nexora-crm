import Link from "next/link"
import { ArrowRight, BarChart3, CheckCircle2, Layers3, ShieldCheck, Sparkles, Users } from "lucide-react"

import { NexoraLogo } from "@/components/brand/nexora-logo"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"

const capabilities = [
  { title: "Lead clarity", description: "Qualify, assign, and move opportunities forward with a complete activity trail.", icon: Users },
  { title: "Operational control", description: "Give admins the right access while your superadmin retains governance.", icon: ShieldCheck },
  { title: "Useful reporting", description: "See pipeline health, conversion, sources, and follow-up pressure at a glance.", icon: BarChart3 },
]

export default function HomePage() {
  return (
    <main className="min-h-screen overflow-hidden">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6"><NexoraLogo /><Link href="/login"><Button variant="outline" className="bg-white/70">Workspace login</Button></Link></header>
      <section className="mx-auto grid max-w-7xl items-center gap-16 px-6 pb-24 pt-14 lg:grid-cols-[1.02fr_0.98fr] lg:pt-24">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-100 bg-white/80 px-3 py-1.5 text-xs font-semibold text-indigo-700 shadow-sm"><Sparkles className="h-3.5 w-3.5" />Built for focused revenue teams</div>
          <h1 className="mt-7 max-w-4xl text-5xl font-semibold leading-[1.02] tracking-[-0.055em] text-slate-950 sm:text-6xl lg:text-7xl">Relationships move faster when the work stays clear.</h1>
          <p className="mt-7 max-w-xl text-lg leading-8 text-slate-600">Nexora CRM keeps leads, conversations, follow-ups, imports, and reporting in one thoughtfully designed workspace.</p>
          <div className="mt-9 flex flex-wrap gap-3"><Link href="/login"><Button size="lg" className="gap-2">Open Nexora <ArrowRight className="h-4 w-4" /></Button></Link><span className="inline-flex items-center gap-2 px-3 text-sm text-slate-500"><CheckCircle2 className="h-4 w-4 text-teal-500" />Self-hosted and deployment ready</span></div>
        </div>
        <div className="relative">
          <div className="absolute -inset-10 rounded-full bg-indigo-400/10 blur-3xl" />
          <Card className="surface-panel relative overflow-hidden rounded-[2rem] p-5 sm:p-7">
            <div className="flex items-center justify-between border-b pb-5"><div><p className="text-xs font-semibold uppercase tracking-[0.18em] text-indigo-600">Pipeline pulse</p><p className="mt-1 text-xl font-semibold">This week</p></div><div className="rounded-xl bg-slate-950 p-2.5 text-white"><Layers3 className="h-5 w-5" /></div></div>
            <div className="mt-6 grid grid-cols-3 gap-3">{[["482", "Active leads"], ["68%", "Follow-up rate"], ["24", "Wins"]].map(([value, label]) => <div key={label} className="rounded-2xl bg-slate-50 p-4"><p className="text-2xl font-semibold tracking-tight">{value}</p><p className="mt-1 text-xs text-slate-500">{label}</p></div>)}</div>
            <div className="mt-4 rounded-2xl border bg-white p-5"><div className="flex items-center justify-between"><p className="text-sm font-semibold">Pipeline momentum</p><span className="text-xs font-medium text-teal-600">+18.4%</span></div><div className="mt-6 flex h-36 items-end gap-2">{[38, 53, 44, 72, 63, 86, 78, 96].map((height, index) => <div key={index} className="flex-1 rounded-t-md bg-indigo-500/90" style={{ height: `${height}%`, opacity: 0.48 + index * 0.06 }} />)}</div></div>
          </Card>
        </div>
      </section>
      <section className="border-y bg-white/65"><div className="mx-auto grid max-w-7xl gap-5 px-6 py-16 md:grid-cols-3">{capabilities.map(({ title, description, icon: Icon }) => <div key={title} className="rounded-2xl p-5"><div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600"><Icon className="h-5 w-5" /></div><h2 className="mt-5 text-lg font-semibold">{title}</h2><p className="mt-2 text-sm leading-6 text-slate-600">{description}</p></div>)}</div></section>
    </main>
  )
}
