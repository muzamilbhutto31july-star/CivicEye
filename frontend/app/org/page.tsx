"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import StatCard from "@/components/StatCard";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/lib/auth";
import { API_BASE, api, getToken, jsonBody } from "@/lib/api";
import type {
  AnalyticsSummary,
  ComplaintSummary,
  DepartmentInfo,
  StaffMember,
  SubscriptionStatus,
} from "@/lib/types";

export default function OrganizationDashboard() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [departments, setDepartments] = useState<DepartmentInfo[]>([]);
  const [departmentName, setDepartmentName] = useState("");
  const [subscription, setSubscription] = useState<SubscriptionStatus | null>(null);
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [staffForm, setStaffForm] = useState({ full_name: "", email: "", password: "" });
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const roles = user?.roles.map((role) => role.role_name) ?? [];
  const isAdmin = roles.includes("ORG_ADMIN") || roles.includes("SUPER_ADMIN");

  async function loadAll() {
    try {
      const requests: Promise<unknown>[] = [
        api<AnalyticsSummary>("/api/analytics/summary"),
        api<ComplaintSummary[]>("/api/complaints"),
        api<DepartmentInfo[]>("/api/organizations/mine/departments"),
        api<SubscriptionStatus>("/api/organizations/mine/subscription"),
      ];
      if (isAdmin) {
        requests.push(api<StaffMember[]>("/api/organizations/mine/staff"));
      }
      const [s, c, d, sub, maybeStaff] = (await Promise.all(requests)) as [
        AnalyticsSummary, ComplaintSummary[], DepartmentInfo[], SubscriptionStatus, StaffMember[] | undefined,
      ];
      setSummary(s);
      setComplaints(c);
      setDepartments(d);
      setSubscription(sub);
      if (maybeStaff) setStaff(maybeStaff);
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

  async function addStaffMember(event: React.FormEvent) {
    event.preventDefault();
    try {
      await api("/api/organizations/mine/staff", {
        method: "POST",
        body: jsonBody(staffForm),
      });
      setStaffForm({ full_name: "", email: "", password: "" });
      setNotice("Staff account created.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create staff account");
    }
  }

  async function downloadCsv() {
    try {
      const response = await fetch(`${API_BASE}/api/analytics/export.csv`, {
        headers: { Authorization: `Bearer ${getToken()}` },
      });
      if (!response.ok) throw new Error("Export failed");
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a"); a.href = url;
      a.download = "civiceye-complaints.csv"; a.click();
      URL.revokeObjectURL(url);
    } catch (err) { setError(err instanceof Error ? err.message : "Export failed"); }
  }

  async function downloadPdf() {
    try {
      const response = await fetch(`${API_BASE}/api/analytics/export.pdf`, {
        headers: { Authorization: `Bearer ${getToken()}` },
      });
      if (!response.ok) throw new Error("PDF export failed");
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a"); a.href = url;
      a.download = "civiceye-complaints.pdf"; a.click();
      URL.revokeObjectURL(url);
    } catch (err) { setError(err instanceof Error ? err.message : "PDF export failed"); }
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
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="button" className="btn-secondary" onClick={downloadCsv}>
            Export CSV
          </button>
          <button type="button" className="btn-secondary" onClick={downloadPdf}>
            Export PDF
          </button>
        </div>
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

      {subscription?.plan_name ? (
        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Subscription</h2>
          <p className="mt-2 text-sm text-slate-700">
            Plan: <strong>{subscription.plan_name}</strong>
            {subscription.billing_period ? ` (${subscription.billing_period.toLowerCase()})` : ""} ·
            status {String(subscription.subscription_status ?? "unknown").toLowerCase()} ·
            organization users {subscription.current_users}
            {subscription.max_users ? ` of ${subscription.max_users} allowed` : " (unlimited)"}
          </p>
        </section>
      ) : null}

      {isAdmin ? (
        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Staff management</h2>
          <ul className="mt-3 space-y-2">
            {staff.map((member) => (
              <li key={member.user_id}
                  className="flex items-center justify-between gap-3 rounded-lg bg-slate-50 px-3 py-2 text-sm">
                <span className="min-w-0">
                  <span className="block truncate text-slate-800">{member.full_name}</span>
                  <span className="text-xs text-slate-400">
                    {member.email} · {member.role === "ORG_ADMIN" ? "administrator" : "staff"}
                  </span>
                </span>
                <span className={`pill ${member.is_active ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-700"}`}>
                  {member.is_active ? "active" : "suspended"}
                </span>
              </li>
            ))}
            {staff.length === 0 ? <li className="text-sm text-slate-500">No staff accounts yet.</li> : null}
          </ul>
          <form className="mt-4 grid gap-3 sm:grid-cols-3" onSubmit={addStaffMember}>
            <input className="input" required minLength={2} placeholder="Full name"
                   value={staffForm.full_name}
                   onChange={(e) => setStaffForm({ ...staffForm, full_name: e.target.value })} />
            <input className="input" required type="email" placeholder="Email"
                   value={staffForm.email}
                   onChange={(e) => setStaffForm({ ...staffForm, email: e.target.value })} />
            <div className="flex gap-2">
              <input className="input" required minLength={8} type="password" placeholder="Password"
                     value={staffForm.password}
                     onChange={(e) => setStaffForm({ ...staffForm, password: e.target.value })} />
              <button type="submit" className="btn-primary shrink-0 !px-3">Add</button>
            </div>
          </form>
          {subscription?.max_users && subscription.current_users >= subscription.max_users ? (
            <p className="mt-2 text-xs text-amber-700">
              Plan limit reached ({subscription.max_users} users). Upgrade the subscription to add more staff.
            </p>
          ) : null}
        </section>
      ) : null}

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
