"use client"

import { useEffect } from "react"
import { useQuery } from "@tanstack/react-query"

import { NexoraLogo } from "@/components/brand/nexora-logo"
import { getWorkspace } from "@/lib/api/saas"
import { cn } from "@/lib/utils"

export function WorkspaceBrandProvider() {
  const workspace = useQuery({ queryKey: ["workspace"], queryFn: getWorkspace, staleTime: 60_000 })
  useEffect(() => {
    if (!workspace.data) return
    document.documentElement.style.setProperty("--primary", workspace.data.primary_color)
    document.documentElement.style.setProperty("--ring", workspace.data.primary_color)
    document.title = workspace.data.brand_name || "Nexora CRM"
    return () => {
      document.documentElement.style.removeProperty("--primary")
      document.documentElement.style.removeProperty("--ring")
    }
  }, [workspace.data])
  return null
}

export function WorkspaceIdentity({ inverted = false, compact = false }: { inverted?: boolean; compact?: boolean }) {
  const workspace = useQuery({ queryKey: ["workspace"], queryFn: getWorkspace, staleTime: 60_000 })
  if (!workspace.data) return <NexoraLogo inverted={inverted} compact={compact} />
  const name = workspace.data.brand_name || "Nexora CRM"
  return <div className="flex items-center gap-3" aria-label={name}>
    {workspace.data.logo_url ? <div className="h-10 w-10 shrink-0 rounded-xl bg-white bg-contain bg-center bg-no-repeat shadow-sm" style={{ backgroundImage: `url("${workspace.data.logo_url.replaceAll('"', "%22")}")` }} /> : <NexoraLogo inverted={inverted} compact />}
    {!compact && <div className="min-w-0"><p className={cn("truncate text-[17px] font-bold leading-none tracking-[-0.03em]", inverted ? "text-white" : "text-slate-950")}>{name}</p><p className={cn("mt-1 text-[10px] font-semibold uppercase tracking-[0.2em]", inverted ? "text-indigo-200" : "text-slate-500")}>Workspace</p></div>}
  </div>
}
