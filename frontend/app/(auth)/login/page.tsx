"use client"

import { useMutation } from "@tanstack/react-query"
import { zodResolver } from "@hookform/resolvers/zod"
import { ArrowRight, Check, LoaderCircle, LockKeyhole, Mail } from "lucide-react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { useForm } from "react-hook-form"
import toast from "react-hot-toast"

import { NexoraLogo } from "@/components/brand/nexora-logo"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { getMe, login } from "@/lib/api/auth"
import { LoginSchema, loginSchema } from "@/lib/schemas/auth"
import { useAuthStore } from "@/lib/store/auth"

const benefits = ["One clear view of every lead", "Admin-controlled access", "Meta templates managed in-app"]

export default function LoginPage() {
  const router = useRouter()
  const setAuth = useAuthStore((state) => state.setAuth)
  const { register, handleSubmit, formState: { errors } } = useForm<LoginSchema>({ resolver: zodResolver(loginSchema) })

  const mutation = useMutation({
    mutationFn: async (values: LoginSchema) => {
      const tokens = await login(values)
      localStorage.setItem("access_token", tokens.access)
      localStorage.setItem("refresh_token", tokens.refresh)
      const user = await getMe()
      return { user, tokens }
    },
    onSuccess: ({ user, tokens }) => {
      setAuth(user, tokens.access, tokens.refresh)
      router.replace("/dashboard")
    },
    onError: () => toast.error("Email or password is incorrect."),
  })

  return (
    <main className="grid min-h-screen lg:grid-cols-[1.08fr_0.92fr]">
      <section className="relative hidden overflow-hidden bg-[#10142f] p-12 text-white lg:flex lg:flex-col lg:justify-between xl:p-16">
        <div className="absolute -right-28 -top-28 h-80 w-80 rounded-full bg-indigo-500/25 blur-3xl" />
        <div className="absolute -bottom-36 left-20 h-96 w-96 rounded-full bg-cyan-400/10 blur-3xl" />
        <NexoraLogo inverted className="relative" />
        <div className="relative max-w-xl">
          <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300">Revenue operations, simplified</p>
          <h1 className="mt-5 text-5xl font-semibold leading-[1.05] tracking-[-0.045em] xl:text-6xl">Turn every customer signal into a clear next step.</h1>
          <p className="mt-6 max-w-lg text-base leading-7 text-slate-300">Nexora brings lead management, follow-ups, imports, and compliant Meta messaging into one calm workspace.</p>
          <ul className="mt-10 space-y-4">
            {benefits.map((benefit) => <li key={benefit} className="flex items-center gap-3 text-sm text-slate-200"><span className="flex h-6 w-6 items-center justify-center rounded-full bg-white/10"><Check className="h-3.5 w-3.5 text-cyan-300" /></span>{benefit}</li>)}
          </ul>
        </div>
        <p className="relative text-xs text-slate-500">Secure workspace access · Nexora CRM</p>
      </section>

      <section className="flex items-center justify-center px-5 py-12 sm:px-10">
        <div className="w-full max-w-md">
          <NexoraLogo className="mb-10 lg:hidden" />
          <Card className="surface-panel rounded-3xl p-1">
            <CardHeader className="px-7 pb-4 pt-7">
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Welcome back</p>
              <CardTitle className="mt-2 text-3xl tracking-[-0.035em]">Sign in to Nexora</CardTitle>
              <p className="text-sm leading-6 text-muted-foreground">Use your administrator account to continue.</p>
            </CardHeader>
            <CardContent className="px-7 pb-7">
              <form onSubmit={handleSubmit((values) => mutation.mutate(values))} className="space-y-5">
                <div className="space-y-2"><Label htmlFor="email">Email address</Label><div className="relative"><Mail className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" /><Input id="email" autoComplete="email" type="email" className="h-11 pl-10" placeholder="you@company.com" {...register("email")} /></div>{errors.email && <p className="text-sm text-red-600">{errors.email.message}</p>}</div>
                <div className="space-y-2"><Label htmlFor="password">Password</Label><div className="relative"><LockKeyhole className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" /><Input id="password" autoComplete="current-password" type="password" className="h-11 pl-10" placeholder="Enter your password" {...register("password")} /></div>{errors.password && <p className="text-sm text-red-600">{errors.password.message}</p>}</div>
                <div className="text-right"><Link href="/forgot-password" className="text-sm font-medium text-primary hover:underline">Forgot password?</Link></div>
                <Button type="submit" className="h-11 w-full gap-2" disabled={mutation.isPending}>{mutation.isPending ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />}{mutation.isPending ? "Signing in…" : "Continue"}</Button>
              </form>
            </CardContent>
          </Card>
          <p className="mt-6 text-center text-sm text-muted-foreground">Starting a new company? <Link href="/signup" className="font-semibold text-primary hover:underline">Create a workspace</Link></p>
        </div>
      </section>
    </main>
  )
}
