"use client"

import { AlertTriangle, ArrowUpRight, CalendarClock, Target, TrendingUp, UserPlus, Users } from "lucide-react"
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"

import { Badge } from "@/components/ui/badge"
import { Card } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useDashboard } from "@/hooks/use-dashboard"
import { getStatusLabel } from "@/lib/constants/leads"
import { useAuthStore } from "@/lib/store/auth"

const PIE_COLORS = ["#6577ff", "#1fd6c2", "#f6a723", "#ef6461", "#9b6dff", "#4f7cac", "#74b49b"]

export default function DashboardPage() {
  const user = useAuthStore((state) => state.user)
  const { data, isLoading } = useDashboard()

  if (isLoading) return <DashboardSkeleton />
  if (!data) return null

  const statusData = Object.entries(data.status_breakdown).map(([key, value]) => ({ name: getStatusLabel(key), value, key }))
  const sourceData = Object.entries(data.source_breakdown).map(([key, value]) => ({ name: key.charAt(0).toUpperCase() + key.slice(1), count: value }))
  const firstName = user?.first_name || user?.email?.split("@")[0] || "there"

  return (
    <div className="space-y-7">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div><p className="text-xs font-semibold uppercase tracking-[0.18em] text-indigo-600">Workspace overview</p><h1 className="mt-2 text-3xl font-semibold tracking-[-0.04em] text-slate-950 sm:text-4xl">Good to see you, {firstName}.</h1><p className="mt-2 text-sm text-slate-500">Here is what needs attention across your customer pipeline.</p></div>
        <Badge variant="outline" className="w-fit gap-2 bg-white/70 px-3 py-1.5 text-slate-600"><span className="h-2 w-2 rounded-full bg-teal-400" />Live workspace</Badge>
      </header>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Metric icon={Users} label="Total leads" value={data.total_leads} note="All active records" tone="indigo" />
        <Metric icon={UserPlus} label="New today" value={data.today_new_leads} note="Fresh opportunities" tone="teal" />
        <Metric icon={Target} label="Conversion" value={`${data.conversion_rate}%`} note="Lead-to-win rate" tone="violet" />
        <Metric icon={CalendarClock} label="Follow-ups" value={data.reminders.pending} note={data.reminders.overdue ? `${data.reminders.overdue} overdue` : "Nothing overdue"} tone={data.reminders.overdue ? "amber" : "blue"} warning={data.reminders.overdue > 0} />
      </div>

      {data.reminders.today > 0 && <Card className="surface-panel flex items-center justify-between gap-4 rounded-2xl p-4"><div className="flex items-center gap-3"><div className="rounded-xl bg-amber-100 p-2 text-amber-700"><CalendarClock className="h-5 w-5" /></div><div><p className="text-sm font-semibold">{data.reminders.today} follow-up{data.reminders.today === 1 ? "" : "s"} due today</p><p className="text-xs text-muted-foreground">Keep the pipeline moving while intent is fresh.</p></div></div><ArrowUpRight className="h-4 w-4 text-slate-400" /></Card>}

      <div className="grid gap-5 xl:grid-cols-[1.08fr_0.92fr]">
        <Card className="surface-panel rounded-3xl p-5 sm:p-6"><SectionHeading title="Lead sources" eyebrow="Acquisition mix" /><div className="mt-6 h-[260px]">{sourceData.length ? <ResponsiveContainer width="100%" height="100%"><BarChart data={sourceData} margin={{ left: -20, right: 8 }}><CartesianGrid strokeDasharray="4 4" vertical={false} stroke="#e8eaf2" /><XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "#64748b" }} /><YAxis axisLine={false} tickLine={false} allowDecimals={false} tick={{ fontSize: 11, fill: "#94a3b8" }} /><Tooltip cursor={{ fill: "#f5f6fb" }} /><Bar dataKey="count" fill="#6577ff" radius={[7, 7, 0, 0]} maxBarSize={44} /></BarChart></ResponsiveContainer> : <EmptyChart />}</div></Card>
        <Card className="surface-panel rounded-3xl p-5 sm:p-6"><SectionHeading title="Pipeline stages" eyebrow="Current distribution" /><div className="mt-5 grid items-center gap-5 sm:grid-cols-[210px_1fr] xl:grid-cols-1 2xl:grid-cols-[210px_1fr]">{statusData.length ? <><div className="h-[210px]"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={statusData} dataKey="value" nameKey="name" innerRadius={57} outerRadius={88} paddingAngle={3}>{statusData.map((entry, i) => <Cell key={entry.key} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer></div><div className="grid grid-cols-2 gap-x-4 gap-y-2">{statusData.map((entry, i) => <div key={entry.key} className="flex items-center justify-between gap-3 text-xs"><span className="flex items-center gap-2 truncate text-slate-500"><span className="h-2 w-2 shrink-0 rounded-full" style={{ backgroundColor: PIE_COLORS[i % PIE_COLORS.length] }} />{entry.name}</span><span className="font-mono font-semibold">{entry.value}</span></div>)}</div></> : <EmptyChart />}</div></Card>
      </div>

      <Card className="surface-panel rounded-3xl p-5 sm:p-6"><SectionHeading title="Recent activity" eyebrow="Latest movement" /><div className="mt-5 divide-y">{data.recent_activities.length ? data.recent_activities.map((activity) => <div key={activity.id} className="flex gap-4 py-4 first:pt-0 last:pb-0"><div className="mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full border-2 border-white bg-indigo-500 ring-4 ring-indigo-50" /><div className="min-w-0 flex-1"><p className="text-sm text-slate-700">{activity.description}</p><p className="mt-1 text-xs text-slate-400">{activity.user_name} · {new Date(activity.created_at).toLocaleString()}</p></div></div>) : <p className="py-10 text-center text-sm text-slate-400">No recent activity yet.</p>}</div></Card>
    </div>
  )
}

function Metric({ icon: Icon, label, value, note, tone, warning }: { icon: typeof Users; label: string; value: string | number; note: string; tone: string; warning?: boolean }) {
  const tones: Record<string, string> = { indigo: "bg-indigo-50 text-indigo-600", teal: "bg-teal-50 text-teal-600", violet: "bg-violet-50 text-violet-600", amber: "bg-amber-50 text-amber-700", blue: "bg-sky-50 text-sky-600" }
  return <Card className="surface-panel rounded-3xl p-5"><div className="flex items-start justify-between"><div className={`rounded-xl p-2.5 ${tones[tone]}`}><Icon className="h-5 w-5" /></div>{warning ? <AlertTriangle className="h-4 w-4 text-amber-500" /> : <TrendingUp className="h-4 w-4 text-teal-500" />}</div><p className="mt-5 text-sm text-slate-500">{label}</p><p className="mt-1 font-mono text-3xl font-semibold tracking-tight text-slate-950">{value}</p><p className={`mt-2 text-xs ${warning ? "font-medium text-amber-700" : "text-slate-400"}`}>{note}</p></Card>
}
function SectionHeading({ title, eyebrow }: { title: string; eyebrow: string }) { return <div><p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-indigo-500">{eyebrow}</p><h2 className="mt-1 text-lg font-semibold tracking-tight">{title}</h2></div> }
function EmptyChart() { return <div className="flex h-full items-center justify-center text-sm text-slate-400">No data available yet.</div> }
function DashboardSkeleton() { return <div className="space-y-6"><Skeleton className="h-20 w-full rounded-3xl" /><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{[1,2,3,4].map((i) => <Skeleton key={i} className="h-44 rounded-3xl" />)}</div><div className="grid gap-5 xl:grid-cols-2"><Skeleton className="h-96 rounded-3xl" /><Skeleton className="h-96 rounded-3xl" /></div></div> }
