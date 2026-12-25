export type Role = "manager" | "lead" | "engineer";
export type Status = "todo" | "in_progress" | "blocked" | "done";
export interface User { id: number; email: string; name: string; account_type: "admin" | "manager" | "engineer"; active: boolean }
export interface Versioned { id: number; version: number }
export interface Project extends Versioned {
  code: string; name: string; description: string; status: string;
  role: Role; progress: number; activities: number; overdue: number;
}
export interface Member { user_id: number; name: string; email: string; role: Role }
export interface Activity extends Versioned {
  project_id: number; title: string; description: string; owner_id: number | null;
  start_date: string | null; due_date: string | null; status: Status; percent: number;
  priority: "low" | "medium" | "high"; archived: boolean;
}
export interface Task extends Activity { project_name: string; role: Role }
export interface Link extends Versioned { project_id: number; title: string; url: string; note: string; archived: boolean }
export interface Personal extends Versioned { title: string; notes: string; status: Status; due_date: string | null; archived: boolean }
export interface Entry { version: number; snapshot: Record<string, unknown>; changed_by: string; changed_at: string; note: string }

export class ApiError extends Error {
  constructor(public status: number, message: string, public current?: Record<string, unknown>) {
    super(message);
  }
}

export async function api<T = unknown>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: { "X-Requested-With": "tracker", ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && path !== "/auth/login" && path !== "/auth/me") location.reload();
    const d = data.detail;
    const message = typeof d === "string" ? d
      : Array.isArray(d) ? d.map((e) => `${e.loc?.at(-1)}: ${e.msg}`).join("; ")
      : d?.message ?? "Something went wrong";
    throw new ApiError(response.status, message, d?.current);
  }
  return data as T;
}
