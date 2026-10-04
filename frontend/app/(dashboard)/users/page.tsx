"use client"

import { useState } from "react"
import { Plus, Search, ShieldCheck, UserCog } from "lucide-react"
import { useDebounce } from "use-debounce"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { useCreateUser, useDeleteUser, useUpdateUser, useUsers } from "@/hooks/use-users"
import { User } from "@/lib/types/user"

const emptyCreateForm = { email: "", first_name: "", last_name: "", role: "admin" as const, password: "" }

export default function UsersPage() {
  const [searchInput, setSearchInput] = useState("")
  const [debouncedSearch] = useDebounce(searchInput, 300)
  const { data: users, isLoading } = useUsers(debouncedSearch)
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [editUser, setEditUser] = useState<User | null>(null)
  const [createForm, setCreateForm] = useState(emptyCreateForm)
  const [editForm, setEditForm] = useState({ first_name: "", last_name: "", email: "" })
  const createUser = useCreateUser()
  const updateUser = useUpdateUser()
  const deactivateUser = useDeleteUser()

  function openEditDialog(user: User) {
    setEditUser(user)
    setEditForm({ first_name: user.first_name, last_name: user.last_name, email: user.email })
  }

  return (
    <div className="space-y-7">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between"><div><p className="text-xs font-semibold uppercase tracking-[0.18em] text-indigo-600">Access control</p><h1 className="mt-2 text-3xl font-semibold tracking-[-0.04em] sm:text-4xl">Workspace admins</h1><p className="mt-2 text-sm text-slate-500">Create and manage administrator access. The superadmin role cannot be delegated here.</p></div><Button onClick={() => setShowCreateDialog(true)} className="gap-2"><Plus className="h-4 w-4" />Add admin</Button></header>
      <Card className="surface-panel rounded-3xl p-4 sm:p-5"><div className="relative max-w-md"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" /><Input aria-label="Search administrators" placeholder="Search by name or email" value={searchInput} onChange={(event) => setSearchInput(event.target.value)} className="bg-white pl-9" /></div></Card>
      {isLoading ? <Skeleton className="h-72 rounded-3xl" /> : !users?.results.length ? <Card className="surface-panel flex flex-col items-center rounded-3xl px-6 py-20 text-center"><UserCog className="h-8 w-8 text-slate-400" /><h2 className="mt-4 font-semibold">No administrators found</h2><p className="mt-1 text-sm text-slate-500">Try a different search or create an admin.</p></Card> : <Card className="surface-panel overflow-hidden rounded-3xl"><div className="overflow-x-auto"><Table><TableHeader><TableRow><TableHead>Name</TableHead><TableHead>Email</TableHead><TableHead>Role</TableHead><TableHead>Status</TableHead><TableHead>Joined</TableHead><TableHead className="text-right">Actions</TableHead></TableRow></TableHeader><TableBody>{users.results.map((user) => <TableRow key={user.id}><TableCell className="font-medium">{[user.first_name, user.last_name].filter(Boolean).join(" ") || "Unnamed user"}</TableCell><TableCell>{user.email}</TableCell><TableCell><Badge variant="outline" className="gap-1.5 capitalize"><ShieldCheck className="h-3 w-3" />{user.role === "superadmin" ? "Superadmin" : "Admin"}</Badge></TableCell><TableCell><Badge variant={user.is_active ? "secondary" : "destructive"}>{user.is_active ? "Active" : "Inactive"}</Badge></TableCell><TableCell>{user.date_joined ? new Date(user.date_joined).toLocaleDateString() : "—"}</TableCell><TableCell className="text-right"><div className="flex justify-end gap-2"><Button variant="outline" size="sm" onClick={() => openEditDialog(user)}>Edit</Button>{user.role !== "superadmin" && user.is_active && <Button variant="outline" size="sm" className="text-red-600" onClick={() => deactivateUser.mutate(user.id)}>Deactivate</Button>}</div></TableCell></TableRow>)}</TableBody></Table></div></Card>}

      <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}><DialogContent className="sm:max-w-md"><DialogHeader><DialogTitle>Add an administrator</DialogTitle><p className="text-sm text-muted-foreground">This account will have full CRM operating access, but cannot create other admins.</p></DialogHeader><div className="grid gap-4 py-2"><div className="grid gap-4 sm:grid-cols-2"><Field label="First name" value={createForm.first_name} onChange={(value) => setCreateForm({ ...createForm, first_name: value })} /><Field label="Last name" value={createForm.last_name} onChange={(value) => setCreateForm({ ...createForm, last_name: value })} /></div><Field label="Email" type="email" value={createForm.email} onChange={(value) => setCreateForm({ ...createForm, email: value })} /><Field label="Temporary password" type="password" value={createForm.password} onChange={(value) => setCreateForm({ ...createForm, password: value })} /></div><DialogFooter><Button onClick={() => createUser.mutate(createForm, { onSuccess: () => { setShowCreateDialog(false); setCreateForm(emptyCreateForm) } })} disabled={createUser.isPending || !createForm.email || !createForm.password || !createForm.first_name}>{createUser.isPending ? "Creating…" : "Create admin"}</Button></DialogFooter></DialogContent></Dialog>

      <Dialog open={Boolean(editUser)} onOpenChange={(open) => !open && setEditUser(null)}><DialogContent className="sm:max-w-md"><DialogHeader><DialogTitle>Edit administrator</DialogTitle></DialogHeader><div className="grid gap-4 py-2"><div className="grid gap-4 sm:grid-cols-2"><Field label="First name" value={editForm.first_name} onChange={(value) => setEditForm({ ...editForm, first_name: value })} /><Field label="Last name" value={editForm.last_name} onChange={(value) => setEditForm({ ...editForm, last_name: value })} /></div><Field label="Email" type="email" value={editForm.email} onChange={(value) => setEditForm({ ...editForm, email: value })} /><p className="rounded-xl bg-muted p-3 text-xs leading-5 text-muted-foreground">Role changes are deliberately disabled. Superadmin access must only be created through the secure server command.</p></div><DialogFooter><Button onClick={() => editUser && updateUser.mutate({ id: editUser.id, data: editForm }, { onSuccess: () => setEditUser(null) })} disabled={updateUser.isPending}>{updateUser.isPending ? "Saving…" : "Save changes"}</Button></DialogFooter></DialogContent></Dialog>
    </div>
  )
}

function Field({ label, value, onChange, type = "text" }: { label: string; value: string; onChange: (value: string) => void; type?: string }) { const id = label.toLowerCase().replaceAll(" ", "-"); return <div className="space-y-2"><Label htmlFor={id}>{label}</Label><Input id={id} type={type} value={value} onChange={(event) => onChange(event.target.value)} /></div> }
