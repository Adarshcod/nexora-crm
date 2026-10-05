"use client"

import Link from "next/link"
import { use, useState } from "react"
import { useMutation } from "@tanstack/react-query"
import { LoaderCircle } from "lucide-react"

import { NexoraLogo } from "@/components/brand/nexora-logo"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { confirmPasswordReset } from "@/lib/api/saas"

export default function ResetPasswordPage({ params }: { params: Promise<{ uid: string; token: string }> }) {
  const { uid, token } = use(params)
  const [password, setPassword] = useState("")
  const mutation = useMutation({ mutationFn: () => confirmPasswordReset(uid, token, password) })
  return <main className="flex min-h-screen items-center justify-center px-5"><section className="surface-panel w-full max-w-md rounded-3xl p-8"><NexoraLogo /><h1 className="mt-8 text-3xl font-black">Choose a new password</h1>{mutation.isSuccess ? <div className="mt-6 rounded-2xl bg-emerald-50 p-5 text-sm text-emerald-800">Your password has been changed. <Link href="/login" className="font-bold underline">Sign in</Link>.</div> : <><p className="mt-2 text-sm text-slate-500">Use at least 12 characters and avoid reused or common passwords.</p><div className="mt-6"><Label htmlFor="password">New password</Label><Input id="password" type="password" autoComplete="new-password" className="mt-2 h-11" value={password} onChange={(event) => setPassword(event.target.value)} /><Button className="mt-4 h-11 w-full" disabled={password.length < 12 || mutation.isPending} onClick={() => mutation.mutate()}>{mutation.isPending && <LoaderCircle className="animate-spin"/>}Update password</Button>{mutation.isError && <p className="mt-3 text-sm text-red-600">This link is invalid, expired, or the password does not meet policy.</p>}</div></>}</section></main>
}
