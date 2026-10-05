"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { Building2, LayoutDashboard, LogOut, Megaphone, Menu, Settings, ShieldCheck, Upload, Users } from "lucide-react"

import { WorkspaceIdentity } from "@/components/brand/WorkspaceBrand"
import NotificationBell from "@/components/layout/NotificationBell"
import { Button } from "@/components/ui/button"
import { Sheet, SheetClose, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet"
import { useAuthStore } from "@/lib/store/auth"
import { cn } from "@/lib/utils"

const links = [
  { label: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { label: "Leads", href: "/leads", icon: Users },
  { label: "Messaging", href: "/campaigns", icon: Megaphone },
  { label: "Imports", href: "/imports", icon: Upload },
]

export default function MobileNav() {
  const pathname = usePathname()
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)

  return (
    <div className="lg:hidden">
      <header className="fixed inset-x-0 top-0 z-40 flex h-16 items-center justify-between border-b border-white/70 bg-white/90 px-4 backdrop-blur-xl">
        <Link href="/dashboard"><WorkspaceIdentity /></Link>
        <div className="flex items-center gap-1">
          <NotificationBell compact />
          <Sheet>
            <SheetTrigger asChild><Button variant="ghost" size="icon-sm" aria-label="Open navigation"><Menu className="h-5 w-5" /></Button></SheetTrigger>
            <SheetContent side="right" className="w-[88%] max-w-sm p-0">
              <SheetHeader className="border-b p-5 text-left">
                <SheetTitle><WorkspaceIdentity /></SheetTitle>
                <p className="truncate text-sm text-muted-foreground">{user?.email}</p>
              </SheetHeader>
              <nav className="space-y-1 p-4" aria-label="Mobile navigation">
                {[...links,
                  ...(user?.role === "superadmin" ? [{ label: "Admin access", href: "/users", icon: ShieldCheck }, { label: "Workspace & billing", href: "/settings/workspace", icon: Building2 }] : []),
                  { label: "Custom fields", href: "/settings/custom-fields", icon: Settings },
                ].map(({ label, href, icon: Icon }) => (
                  <SheetClose asChild key={href}>
                    <Link href={href} className={cn("flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium", pathname.startsWith(href) ? "bg-primary text-primary-foreground" : "text-slate-600 hover:bg-muted")}>
                      <Icon className="h-4 w-4" />{label}
                    </Link>
                  </SheetClose>
                ))}
                <button onClick={logout} className="mt-5 flex w-full items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium text-red-600 hover:bg-red-50">
                  <LogOut className="h-4 w-4" />Sign out
                </button>
              </nav>
            </SheetContent>
          </Sheet>
        </div>
      </header>
      <nav className="fixed inset-x-3 bottom-3 z-30 grid grid-cols-4 rounded-2xl border border-white/80 bg-white/95 p-1.5 shadow-2xl shadow-slate-900/15 backdrop-blur-xl">
        {links.map(({ label, href, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(`${href}/`)
          return <Link key={href} href={href} className={cn("flex flex-col items-center gap-1 rounded-xl py-2 text-[10px] font-medium", active ? "bg-slate-950 text-white" : "text-slate-500")}><Icon className="h-4 w-4" />{label}</Link>
        })}
      </nav>
    </div>
  )
}
