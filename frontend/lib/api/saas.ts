import api from "@/lib/api/client"

export interface Plan {
  id: number
  slug: string
  name: string
  description: string
  monthly_price: string
  currency: string
  max_users: number
  max_leads: number
  monthly_messages: number
  storage_mb: number
  features: string[]
}

export interface Workspace {
  id: string
  name: string
  slug: string
  status: string
  brand_name: string
  primary_color: string
  logo_url: string
  custom_domain: string
  legal_name: string
  support_email: string
  onboarding_completed: boolean
  trial_ends_at: string | null
  plan: Plan
  usage: Record<string, { used: number; limit: number }>
}

export interface AsyncJob {
  id: number
  status: "queued" | "running" | "done" | "failed"
  checksum: string
  size_bytes: number
  error: string
  created_at: string
  completed_at: string | null
  expires_at: string | null
  download_url: string
  kind?: string
  restored_at?: string | null
}

export interface Connection {
  id: number
  provider: string
  is_enabled: boolean
  configuration: Record<string, unknown>
  secrets_configured: boolean
  last_tested_at: string | null
  last_error: string
  updated_at: string
}

export interface AuditEntry {
  id: number
  actor_email: string | null
  action: string
  method: string
  path: string
  ip_address: string | null
  request_id: string
  created_at: string
}

const results = <T>(data: T[] | { results: T[] }) => Array.isArray(data) ? data : data.results

export const getPlans = async () => results((await api.get<Plan[] | { results: Plan[] }>("/plans/")).data)
export const registerWorkspace = async (payload: Record<string, unknown>) => (await api.post("/onboarding/register/", payload)).data
export const requestPasswordReset = async (email: string) => (await api.post("/password-reset/request/", { email })).data
export const confirmPasswordReset = async (uid: string, token: string, password: string) => (await api.post("/password-reset/confirm/", { uid, token, password })).data
export const getWorkspace = async () => (await api.get<Workspace>("/organization/")).data
export const updateWorkspace = async (payload: Partial<Workspace>) => (await api.patch<Workspace>("/organization/", payload)).data
export const startCheckout = async (planId: number) => (await api.post<{ url: string }>("/billing/checkout/", { plan_id: planId })).data
export const openBillingPortal = async () => (await api.post<{ url: string }>("/billing/portal/")).data
export const getConnections = async () => results((await api.get<Connection[] | { results: Connection[] }>("/integrations/")).data)
export const saveConnection = async (payload: Partial<Connection> & { provider: string; secrets?: Record<string, string> }) => {
  if (payload.id) return (await api.patch<Connection>(`/integrations/${payload.id}/`, payload)).data
  return (await api.post<Connection>("/integrations/", payload)).data
}
export const testConnection = async (id: number) => (await api.post(`/integrations/${id}/test/`)).data
export const getExports = async () => results((await api.get<AsyncJob[] | { results: AsyncJob[] }>("/data-exports/")).data)
export const createExport = async () => (await api.post<AsyncJob>("/data-exports/")).data
export const getBackups = async () => results((await api.get<AsyncJob[] | { results: AsyncJob[] }>("/backups/")).data)
export const createBackup = async () => (await api.post<AsyncJob>("/backups/")).data
export const restoreBackup = async (id: number) => (await api.post(`/backups/${id}/restore/`)).data
export const getAuditLog = async () => results((await api.get<AuditEntry[] | { results: AuditEntry[] }>("/audit-logs/?ordering=-created_at")).data)
export const requestAccountDeletion = async (confirmation: string) => (await api.post("/account-deletion/", { confirmation })).data
export const cancelAccountDeletion = async () => (await api.delete("/account-deletion/")).data
export async function downloadJob(kind: "data-exports" | "backups", id: number) {
  const response = await api.get(`/${kind}/${id}/download/`, { responseType: "blob" })
  const url = URL.createObjectURL(response.data)
  const anchor = document.createElement("a")
  anchor.href = url
  anchor.download = `nexora-${kind}-${id}.zip`
  anchor.click()
  URL.revokeObjectURL(url)
}
