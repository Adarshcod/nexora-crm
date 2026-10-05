import api from "@/lib/api/client"

export interface AutomationRule {
  id: number
  name: string
  trigger: "lead_created" | "lead_status_changed" | "website_lead_captured"
  template: number
  template_name: string
  trigger_status: string
  lead_source: string
  delay_minutes: number
  is_active: boolean
  run_count: number
  sent_count: number
  failed_count: number
  updated_at: string
}

export interface AutomationRun {
  id: number
  rule_name: string
  lead_name: string
  phone: string
  status: string
  error_reason: string
  scheduled_for: string
  completed_at: string | null
}

export async function getAutomations(): Promise<AutomationRule[]> {
  const { data } = await api.get<AutomationRule[] | { results: AutomationRule[] }>("/automations/")
  return Array.isArray(data) ? data : data.results
}

export async function createAutomation(payload: Omit<AutomationRule, "id" | "template_name" | "run_count" | "sent_count" | "failed_count" | "updated_at">) {
  return (await api.post<AutomationRule>("/automations/", payload)).data
}

export async function updateAutomation(id: number, payload: Partial<AutomationRule>) {
  return (await api.patch<AutomationRule>(`/automations/${id}/`, payload)).data
}

export async function deleteAutomation(id: number) {
  await api.delete(`/automations/${id}/`)
}

export async function getAutomationRuns(): Promise<AutomationRun[]> {
  const { data } = await api.get<AutomationRun[] | { results: AutomationRun[] }>("/automation-runs/?ordering=-scheduled_for")
  return Array.isArray(data) ? data : data.results
}
