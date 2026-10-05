"use client"

import Link from "next/link"
import { useState } from "react"
import { useMutation } from "@tanstack/react-query"
import { LoaderCircle, MailCheck } from "lucide-react"

import { NexoraLogo } from "@/components/brand/nexora-logo"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { requestPasswordReset } from "@/lib/api/saas"

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("")
  const mutation = useMutation({ mutationFn: () => requestPasswordReset(email) })
  return <main className="flex min-h-screen items-center justify-center px-5"><section className="surface-panel w-full max-w-md rounded-3xl p-8"><NexoraLogo /><h1 className="mt-8 text-3xl font-black">Reset your password</h1><p className="mt-2 text-sm leading-6 text-slate-500">Enter your account email. For security, the response is identical whether or not an account exists.</p>{mutation.isSuccess ? <div className="mt-6 rounded-2xl bg-emerald-50 p-5 text-sm text-emerald-800"><MailCheck className="mb-2 h-5 w-5"/>If the account exists, a reset link has been sent.</div> : <div className="mt-6"><Label htmlFor="email">Email</Label><Input id="email" type="email" autoComplete="email" className="mt-2 h-11" value={email} onChange={(event) => setEmail(event.target.value)} /><Button className="mt-4 h-11 w-full" disabled={!email || mutation.isPending} onClick={() => mutation.mutate()}>{mutation.isPending && <LoaderCircle className="animate-spin"/>}Send secure link</Button></div>}<Link href="/login" className="mt-6 block text-center text-sm font-semibold text-primary">Back to sign in</Link></section></main>
}
