"use client"

import Link from "next/link"
import { useState } from "react"
import { useMutation } from "@tanstack/react-query"
import { ArrowRight, CheckCircle2, LoaderCircle } from "lucide-react"
import { useRouter } from "next/navigation"
import toast from "react-hot-toast"

import { NexoraLogo } from "@/components/brand/nexora-logo"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { registerWorkspace } from "@/lib/api/saas"

export default function SignupPage() {
  const router = useRouter()
  const [form, setForm] = useState({ company_name: "", first_name: "", last_name: "", email: "", password: "", accept_terms: false, accept_privacy: false })
  const mutation = useMutation({ mutationFn: () => registerWorkspace(form), onSuccess: () => { toast.success("Workspace created. Sign in to continue."); router.push("/login") }, onError: () => toast.error("Workspace could not be created. Check the form or installation setup.") })
  return <main className="min-h-screen px-5 py-10 sm:px-8"><div className="mx-auto max-w-3xl"><div className="flex items-center justify-between"><NexoraLogo /><Link href="/login" className="text-sm font-semibold text-primary">Sign in</Link></div><section className="surface-panel mt-10 rounded-3xl p-6 sm:p-9"><p className="text-xs font-bold uppercase tracking-[0.2em] text-indigo-600">14-day trial</p><h1 className="mt-3 text-3xl font-black tracking-tight sm:text-4xl">Create your Nexora workspace</h1><p className="mt-2 text-sm text-slate-500">The first account is the workspace owner and can invite administrators.</p><div className="mt-7 grid gap-4 sm:grid-cols-2"><Field label="Company name" value={form.company_name} onChange={(value) => setForm({ ...form, company_name: value })} /><Field label="Work email" type="email" value={form.email} onChange={(value) => setForm({ ...form, email: value })} /><Field label="First name" value={form.first_name} onChange={(value) => setForm({ ...form, first_name: value })} /><Field label="Last name" value={form.last_name} onChange={(value) => setForm({ ...form, last_name: value })} /><div className="sm:col-span-2"><Field label="Password" type="password" value={form.password} onChange={(value) => setForm({ ...form, password: value })} /><p className="mt-1 text-xs text-slate-400">Use at least 12 characters; common or numeric-only passwords are rejected.</p></div></div><div className="mt-6 space-y-3 text-sm"><label className="flex gap-3"><input type="checkbox" checked={form.accept_terms} onChange={(event) => setForm({ ...form, accept_terms: event.target.checked })} /><span>I accept the <Link href="/terms" target="_blank" className="font-semibold text-primary">Terms of Service</Link>.</span></label><label className="flex gap-3"><input type="checkbox" checked={form.accept_privacy} onChange={(event) => setForm({ ...form, accept_privacy: event.target.checked })} /><span>I acknowledge the <Link href="/privacy" target="_blank" className="font-semibold text-primary">Privacy Policy</Link>.</span></label></div><Button className="mt-7 h-11 w-full" disabled={mutation.isPending || !form.company_name || !form.email || !form.password || !form.accept_terms || !form.accept_privacy} onClick={() => mutation.mutate()}>{mutation.isPending ? <LoaderCircle className="animate-spin" /> : <ArrowRight />}{mutation.isPending ? "Creating secure workspace…" : "Start trial"}</Button><div className="mt-6 flex items-center gap-2 text-xs text-slate-500"><CheckCircle2 className="h-4 w-4 text-emerald-600"/>Tenant-isolated data, encrypted provider credentials, and no card required by Nexora.</div></section></div></main>
}

function Field({ label, value, onChange, type = "text" }: { label: string; value: string; onChange: (value: string) => void; type?: string }) { const id = label.toLowerCase().replaceAll(" ", "-"); return <div><Label htmlFor={id}>{label}</Label><Input id={id} type={type} className="mt-2 h-11" value={value} onChange={(event) => onChange(event.target.value)} /></div> }
