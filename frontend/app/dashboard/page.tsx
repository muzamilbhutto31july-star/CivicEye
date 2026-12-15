"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import StatCard from "@/components/StatCard";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import type { AnalyticsSummary, ComplaintSummary, NotificationItem } from "@/lib/types";

export default function CitizenDashboard() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [s, c, n] = await Promise.all([
          api<AnalyticsSummary>("/api/analytics/summary"),
          api<ComplaintSummary[]>("/api/complaints"),
          api<NotificationItem[]>("/api/notifications"),
        ]);
        if (!cancelled) {
          setSummary(s);
          setComplaints(c);
          setNotifications(n);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load dashboard");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Welcome back{user ? `, ${user.full_name.split(" ")[0]}` : ""}
          </h1>
          <p className="text-sm text-slate-600">Here is how your reports are progressing.</p>
        </div>
        <Link href="/report" className="btn-primary">Report a problem</Link>
      </div>

      {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Total reports" value={summary?.total ?? "…"} />
        <StatCard label="Awaiting action" value={summary?.pending ?? "…"} tone="warning" />
        <StatCard label="Resolved" value={summary?.resolved ?? "…"} tone="positive" />
        <StatCard label="Reopened" value={summary?.reopened ?? "…"} tone="danger" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <section className="card lg:col-span-2">
          <h2 className="text-base font-semibold text-slate-900">Recent reports</h2>
          {complaints.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">
              You have not reported a problem yet. <Link className="text-civic-700" href="/report">Submit your first report</Link>.
            </p>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100">
              {complaints.slice(0, 6).map((complaint) => (
                <li key={complaint.complaint_id}>
                  <Link
                    href={`/complaints/${complaint.reference_number}`}
                    className="flex items-center justify-between gap-4 py-3 transition hover:bg-slate-50"
                  >
                    <span className="min-w-0">
                      <span className="block truncate font-medium text-slate-800">{complaint.title}</span>
                      <span className="text-xs text-slate-400">
                        {complaint.reference_number} ·{" "}
                        {complaint.created_at ? new Date(complaint.created_at).toLocaleDateString() : ""}
                      </span>
                    </span>
                    <span className="pill bg-slate-100 text-slate-700">
                      {complaint.status.replace(/_/g, " ").toLowerCase()}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <h2 className="text-base font-semibold text-slate-900">Notifications</h2>
          {notifications.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">Nothing new right now.</p>
          ) : (
            <ul className="mt-4 space-y-3">
              {notifications.slice(0, 6).map((item) => (
                <li key={item.notification_id} className="rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
                  {item.message}
                  <span className="mt-1 block text-xs text-slate-400">
                    {item.created_at ? new Date(item.created_at).toLocaleString() : ""}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
