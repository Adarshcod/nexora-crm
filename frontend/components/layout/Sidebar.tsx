"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { Building2, DatabaseZap, LayoutDashboard, LogOut, Megaphone, Settings, ShieldCheck, Upload, Users } from "lucide-react"

import { WorkspaceIdentity } from "@/components/brand/WorkspaceBrand"
import NotificationBell from "@/components/layout/NotificationBell"
import { cn } from "@/lib/utils"
import { useAuthStore } from "@/lib/store/auth"

const primaryLinks = [
  { label: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { label: "Leads", href: "/leads", icon: Users },
  { label: "Messaging", href: "/campaigns", icon: Megaphone },
  { label: "Data imports", href: "/imports", icon: Upload },
]

export default function Sidebar() {
  const pathname = usePathname()
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)

  const linkClass = (href: string) => cn(
    "group flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors",
    pathname === href || pathname.startsWith(`${href}/`)
      ? "bg-white text-slate-950 shadow-sm"
      : "text-slate-300 hover:bg-white/8 hover:text-white",
  )

  return (
    <aside className="hidden w-[272px] shrink-0 flex-col border-r border-white/10 bg-[#10142f] lg:flex">
      <div className="px-6 pb-5 pt-6">
        <WorkspaceIdentity inverted />
        <div className="mt-6 rounded-2xl border border-white/10 bg-white/[0.055] p-4">
          <div className="flex items-center gap-2 text-xs font-medium text-indigo-200">
            <DatabaseZap className="h-3.5 w-3.5 text-cyan-300" />
            Revenue workspace
          </div>
          <p className="mt-2 text-xs leading-5 text-slate-400">A single source of truth for every customer relationship.</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-4" aria-label="Primary navigation">
        <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">Workspace</p>
        {primaryLinks.map(({ label, href, icon: Icon }) => (
          <Link key={href} href={href} className={linkClass(href)}>
            <Icon className="h-[18px] w-[18px]" />
            {label}
          </Link>
        ))}

        <p className="mb-2 mt-7 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">Administration</p>
        {user?.role === "superadmin" && (
          <>
            <Link href="/users" className={linkClass("/users")}>
              <ShieldCheck className="h-[18px] w-[18px]" />
              Admin access
            </Link>
            <Link href="/settings/workspace" className={linkClass("/settings/workspace")}>
              <Building2 className="h-[18px] w-[18px]" />
              Workspace & billing
            </Link>
          </>
        )}
        <Link href="/settings/custom-fields" className={linkClass("/settings/custom-fields")}>
          <Settings className="h-[18px] w-[18px]" />
          Custom fields
        </Link>
      </nav>

      <div className="m-4 rounded-2xl border border-white/10 bg-white/[0.055] p-3">
        <div className="flex items-center gap-3 px-1 py-1.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/20 text-sm font-bold text-indigo-200">
            {(user?.first_name?.[0] || user?.email?.[0] || "N").toUpperCase()}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-white">{[user?.first_name, user?.last_name].filter(Boolean).join(" ") || "Nexora user"}</p>
            <p className="truncate text-xs text-slate-400">{user?.email}</p>
          </div>
        </div>
        <div className="mt-2 grid grid-cols-[1fr_auto] gap-1 border-t border-white/10 pt-2">
          <NotificationBell />
          <button onClick={logout} className="rounded-lg p-2.5 text-slate-400 transition hover:bg-white/10 hover:text-white" aria-label="Sign out">
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </aside>
  )
}
