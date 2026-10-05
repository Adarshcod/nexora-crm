"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { LoaderCircle } from "lucide-react"

import MobileNav from "@/components/layout/MobileNav"
import Sidebar from "@/components/layout/Sidebar"
import { WorkspaceBrandProvider } from "@/components/brand/WorkspaceBrand"
import { useHydration } from "@/lib/hooks/useHydration"
import { useAuthStore } from "@/lib/store/auth"

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const hydrated = useHydration()
  const user = useAuthStore((state) => state.user)

  useEffect(() => {
    if (hydrated && !user) router.replace("/login")
  }, [hydrated, user, router])

  if (!hydrated) {
    return <div className="flex min-h-screen items-center justify-center"><LoaderCircle className="h-6 w-6 animate-spin text-primary" /><span className="sr-only">Loading Nexora CRM</span></div>
  }
  if (!user) return null

  return (
    <div className="flex h-screen overflow-hidden">
      <WorkspaceBrandProvider />
      <Sidebar />
      <MobileNav />
      <main className="min-w-0 flex-1 overflow-y-auto px-4 pb-28 pt-20 sm:px-6 lg:p-8 xl:p-10">
        <div className="mx-auto w-full max-w-[1520px]">{children}</div>
      </main>
    </div>
  )
}
