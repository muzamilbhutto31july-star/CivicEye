"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import StatCard from "@/components/StatCard";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/lib/auth";
import { api, jsonBody } from "@/lib/api";
import type { AnalyticsSummary, ComplaintSummary, DepartmentInfo } from "@/lib/types";

export default function OrganizationDashboard() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [departments, setDepartments] = useState<DepartmentInfo[]>([]);
  const [departmentName, setDepartmentName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const roles = user?.roles.map((role) => role.role_name) ?? [];
  const isAdmin = roles.includes("ORG_ADMIN") || roles.includes("SUPER_ADMIN");

  async function loadAll() {
    try {
      const [s, c, d] = await Promise.all([
        api<AnalyticsSummary>("/api/analytics/summary"),
        api<ComplaintSummary[]>("/api/complaints"),
        api<DepartmentInfo[]>("/api/organizations/mine/departments"),
      ]);
      setSummary(s);
      setComplaints(c);
      setDepartments(d);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    }
  }

  useEffect(() => {
    if (user) void loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.user_id]);

  async function createDepartment(event: React.FormEvent) {
    event.preventDefault();
    try {
      await api("/api/organizations/mine/departments", {
        method: "POST",
        body: jsonBody({ name: departmentName }),
      });
      setDepartmentName("");
      setNotice("Department created.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create department");
    }
  }

  const intake = complaints.filter((c) => ["SUBMITTED", "UNDER_REVIEW", "VERIFIED"].includes(c.status));
  const active = complaints.filter((c) => ["ASSIGNED", "IN_PROGRESS", "REOPENED"].includes(c.status));
  const done = complaints.filter((c) => ["RESOLVED", "CLOSED", "REJECTED"].includes(c.status));

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Organization dashboard</h1>
        <p className="mt-1 text-sm text-slate-600">
          Verify incoming reports, assign work to departments and monitor resolution performance.
        </p>
      </div>

      {notice ? <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p> : null}
      {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Total complaints" value={summary?.total ?? "…"} />
        <StatCard label="Awaiting verification" value={summary?.pending ?? "…"} tone="warning" />
        <StatCard label="Resolved or closed" value={summary?.resolved ?? "…"} tone="positive" />
        <StatCard label="Average citizen rating" value={summary?.average_rating ?? "—"} hint="out of 5" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <section className="card lg:col-span-2">
          <h2 className="text-base font-semibold text-slate-900">Intake queue</h2>
          <p className="mt-1 text-xs text-slate-500">New citizen reports waiting for verification and assignment.</p>
          {intake.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">No pending reports.</p>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100">
              {intake.map((complaint) => (
                <li key={complaint.complaint_id}>
                  <Link href={`/complaints/${complaint.reference_number}`}
                        className="flex items-center justify-between gap-4 py-3 hover:bg-slate-50">
                    <span className="min-w-0">
                      <span className="block truncate font-medium text-slate-800">{complaint.title}</span>
                      <span className="text-xs text-slate-400">{complaint.reference_number}</span>
                    </span>
                    <StatusBadge status={complaint.status} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Departments</h2>
          <ul className="mt-3 space-y-2 text-sm text-slate-700">
            {departments.map((department) => (
              <li key={department.department_id} className="rounded-lg bg-slate-50 px-3 py-2">
                {department.name}
              </li>
            ))}
            {departments.length === 0 ? <li className="text-slate-500">No departments yet.</li> : null}
          </ul>

          {isAdmin ? (
            <form className="mt-4 space-y-2" onSubmit={createDepartment}>
              <label className="label" htmlFor="new-department">Add department</label>
              <input id="new-department" className="input" required minLength={2}
                     placeholder="Roads Department"
                     value={departmentName}
                     onChange={(e) => setDepartmentName(e.target.value)} />
              <button type="submit" className="btn-secondary w-full !py-2">Create department</button>
            </form>
          ) : null}
        </section>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Work in progress</h2>
          {active.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">Nothing currently assigned or in progress.</p>
          ) : (
            <ul className="mt-3 space-y-2">
              {active.map((complaint) => (
                <li key={complaint.complaint_id}>
                  <Link href={`/complaints/${complaint.reference_number}`}
                        className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-800 hover:bg-slate-100">
                    <span className="truncate">{complaint.title}</span>
                    <StatusBadge status={complaint.status} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Completed work</h2>
          {done.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No resolved or closed complaints yet.</p>
          ) : (
            <ul className="mt-3 space-y-2">
              {done.map((complaint) => (
                <li key={complaint.complaint_id}>
                  <Link href={`/complaints/${complaint.reference_number}`}
                        className="flex items-center justify-between rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-900 hover:bg-emerald-100">
                    <span className="truncate">{complaint.title}</span>
                    <StatusBadge status={complaint.status} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      {summary?.top_categories?.length ? (
        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Most reported categories</h2>
          <ul className="mt-3 space-y-2">
            {summary.top_categories.map((row) => (
              <li key={row.category} className="flex items-center gap-3">
                <span className="w-48 truncate text-sm text-slate-700">{row.category}</span>
                <span className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                  <span className="block h-full rounded-full bg-civic-500"
                        style={{ width: `${Math.min(100, (row.count / Math.max(1, summary.total)) * 100)}%` }} />
                </span>
                <span className="text-xs text-slate-500">{row.count}</span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
