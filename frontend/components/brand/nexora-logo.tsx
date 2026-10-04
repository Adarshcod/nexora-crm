import { cn } from "@/lib/utils"

type NexoraLogoProps = {
  compact?: boolean
  inverted?: boolean
  className?: string
}

export function NexoraLogo({ compact = false, inverted = false, className }: NexoraLogoProps) {
  return (
    <div className={cn("flex items-center gap-3", className)} aria-label="Nexora CRM">
      <svg viewBox="0 0 48 48" aria-hidden="true" className="h-10 w-10 shrink-0">
        <rect width="48" height="48" rx="14" fill={inverted ? "#ffffff" : "#10163a"} />
        <path d="M14.5 33.5V14.5L33.5 33.5V14.5" fill="none" stroke={inverted ? "#10163a" : "#ffffff"} strokeLinecap="round" strokeLinejoin="round" strokeWidth="4.5" />
        <circle cx="14.5" cy="14.5" r="3.4" fill="#6577ff" />
        <circle cx="33.5" cy="14.5" r="3.4" fill="#1fd6c2" />
        <circle cx="33.5" cy="33.5" r="3.4" fill="#6577ff" />
      </svg>
      {!compact && (
        <div className="min-w-0">
          <p className={cn("text-[17px] font-bold leading-none tracking-[-0.03em]", inverted ? "text-white" : "text-slate-950")}>Nexora</p>
          <p className={cn("mt-1 text-[10px] font-semibold uppercase tracking-[0.2em]", inverted ? "text-indigo-200" : "text-slate-500")}>CRM</p>
        </div>
      )}
    </div>
  )
}
