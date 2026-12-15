"use client";

import { useEffect, useState } from "react";

import StatCard from "@/components/StatCard";
import { useAuth } from "@/lib/auth";
import { api, jsonBody } from "@/lib/api";
import type { OrganizationInfo } from "@/lib/types";

interface AdminUser {
  user_id: string;
  full_name: string;
  email: string;
  city: string | null;
  is_active: boolean;
  roles: string[];
}

interface AuditRow {
  log_id: string;
  action: string;
  entity_type: string | null;
  created_at: string | null;
}

export default function AdminPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState<{ users: number; organizations: number; complaints: number } | null>(null);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [organizations, setOrganizations] = useState<OrganizationInfo[]>([]);
  const [logs, setLogs] = useState<AuditRow[]>([]);
  const [categoryName, setCategoryName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function loadAll() {
    try {
      const [s, u, o, l] = await Promise.all([
        api<{ users: number; organizations: number; complaints: number }>("/api/admin/platform-stats"),
        api<AdminUser[]>("/api/admin/users"),
        api<OrganizationInfo[]>("/api/organizations"),
        api<AuditRow[]>("/api/admin/audit-logs"),
      ]);
      setStats(s);
      setUsers(u);
      setOrganizations(o);
      setLogs(l);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load platform data");
    }
  }

  useEffect(() => {
    if (user) void loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.user_id]);

  async function setOrganizationStatus(organizationId: string, statusValue: string) {
    try {
      await api(`/api/organizations/${organizationId}/status?status_value=${statusValue}`, { method: "PATCH" });
      setNotice(`Organization marked ${statusValue.toLowerCase()}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  }

  async function setUserActive(userId: string, isActive: boolean) {
    try {
      await api(`/api/admin/users/${userId}/status`, {
        method: "PATCH",
        body: jsonBody({ is_active: isActive }),
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  }

  async function createCategory(event: React.FormEvent) {
    event.preventDefault();
    try {
      await api("/api/admin/categories", {
        method: "POST",
        body: jsonBody({ category_name: categoryName }),
      });
      setCategoryName("");
      setNotice("Category created.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create category");
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Platform administration</h1>
        <p className="mt-1 text-sm text-slate-600">
          Manage users, organizations, categories and audit activity across CivicEye.
        </p>
      </div>

      {notice ? <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p> : null}
      {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Users" value={stats?.users ?? "…"} />
        <StatCard label="Organizations" value={stats?.organizations ?? "…"} />
        <StatCard label="Complaints" value={stats?.complaints ?? "…"} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Organizations</h2>
          <ul className="mt-3 space-y-3">
            {organizations.map((organization) => (
              <li key={organization.organization_id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-50 px-3 py-2">
                <span className="min-w-0">
                  <span className="block truncate text-sm font-medium text-slate-800">{organization.name}</span>
                  <span className="text-xs text-slate-400">
                    {organization.organization_type ?? "organization"} · {organization.status.toLowerCase()}
                  </span>
                </span>
                <span className="flex gap-2">
                  {organization.status !== "ACTIVE" ? (
                    <button type="button" className="btn-primary !py-1.5 !text-xs"
                            onClick={() => setOrganizationStatus(organization.organization_id, "ACTIVE")}>
                      Approve
                    </button>
                  ) : (
                    <button type="button" className="btn-secondary !py-1.5 !text-xs"
                            onClick={() => setOrganizationStatus(organization.organization_id, "SUSPENDED")}>
                      Suspend
                    </button>
                  )}
                </span>
              </li>
            ))}
            {organizations.length === 0 ? <li className="text-sm text-slate-500">No organizations registered.</li> : null}
          </ul>
        </section>

        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Users</h2>
          <ul className="mt-3 space-y-2">
            {users.slice(0, 8).map((row) => (
              <li key={row.user_id}
                  className="flex items-center justify-between gap-3 rounded-lg bg-slate-50 px-3 py-2">
                <span className="min-w-0">
                  <span className="block truncate text-sm text-slate-800">{row.full_name}</span>
                  <span className="text-xs text-slate-400">{row.email} · {row.roles.join(", ") || "no role"}</span>
                </span>
                <button type="button" className="btn-secondary !py-1.5 !text-xs"
                        onClick={() => setUserActive(row.user_id, !row.is_active)}>
                  {row.is_active ? "Suspend" : "Reactivate"}
                </button>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Add complaint category</h2>
          <form className="mt-3 space-y-3" onSubmit={createCategory}>
            <input className="input" required minLength={3} placeholder="Noise Pollution"
                   value={categoryName} onChange={(e) => setCategoryName(e.target.value)} />
            <button type="submit" className="btn-primary">Create category</button>
          </form>
        </section>

        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Recent audit activity</h2>
          <ul className="mt-3 space-y-2 text-sm text-slate-600">
            {logs.slice(0, 10).map((row) => (
              <li key={row.log_id} className="flex justify-between gap-3">
                <span className="truncate">{row.action.toLowerCase().replace(/_/g, " ")}</span>
                <span className="shrink-0 text-xs text-slate-400">
                  {row.created_at ? new Date(row.created_at).toLocaleString() : ""}
                </span>
              </li>
            ))}
            {logs.length === 0 ? <li className="text-slate-500">No activity recorded.</li> : null}
          </ul>
        </section>
      </div>
    </div>
  );
}
