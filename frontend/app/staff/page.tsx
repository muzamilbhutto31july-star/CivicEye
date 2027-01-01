"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import StatCard from "@/components/StatCard";
import { PriorityBadge, StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/lib/auth";
import { api, jsonBody } from "@/lib/api";
import type { ComplaintSummary } from "@/lib/types";

export default function StaffDashboard() {
  const { user } = useAuth();
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    api<ComplaintSummary[]>("/api/complaints")
      .then(setComplaints)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load complaints"));
  }, [user?.user_id]);

  const assigned = complaints.filter((c) => ["ASSIGNED", "IN_PROGRESS", "REOPENED"].includes(c.status));
  const resolved = complaints.filter((c) => ["RESOLVED", "CLOSED"].includes(c.status));

  async function quickUpdate(reference: string, status: string) {
    try {
      await api(`/api/complaints/${reference}/status`, {
        method: "PATCH",
        body: jsonBody({ status }),
      });
      setNotice(`Marked ${reference} as ${status.replace(/_/g, " ").toLowerCase()}.`);
      const updated = await api<ComplaintSummary[]>("/api/complaints");
      setComplaints(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Staff dashboard</h1>
        <p className="mt-1 text-sm text-slate-600">
          View and update complaints assigned to you.
        </p>
      </div>

      {notice ? <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p> : null}
      {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Assigned to me" value={assigned.length} tone="warning" />
        <StatCard label="Resolved" value={resolved.length} tone="positive" />
        <StatCard label="Total" value={complaints.length} />
      </div>

      {/* Assigned complaints */}
      <section className="card">
        <h2 className="text-base font-semibold text-slate-900">Assigned complaints</h2>
        {assigned.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No complaints are currently assigned to you.</p>
        ) : (
          <ul className="mt-4 divide-y divide-slate-100">
            {assigned.map((complaint) => (
              <li key={complaint.complaint_id} className="py-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <Link href={`/complaints/${complaint.reference_number}`}
                          className="block font-semibold text-slate-900 hover:text-civic-700 truncate">
                      {complaint.title}
                    </Link>
                    <div className="mt-1 flex items-center gap-2">
                      <span className="text-xs text-slate-400">{complaint.reference_number}</span>
                      <StatusBadge status={complaint.status} />
                      <PriorityBadge priority={complaint.priority} />
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {complaint.status === "ASSIGNED" && (
                      <button type="button" className="btn-primary !py-1.5 !text-xs"
                              onClick={() => quickUpdate(complaint.reference_number, "IN_PROGRESS")}>
                        Start work
                      </button>
                    )}
                    {complaint.status === "IN_PROGRESS" && (
                      <button type="button" className="btn-primary !py-1.5 !text-xs"
                              onClick={() => quickUpdate(complaint.reference_number, "RESOLVED")}>
                        Mark resolved
                      </button>
                    )}
                    <Link href={`/complaints/${complaint.reference_number}`}
                          className="btn-secondary !py-1.5 !text-xs">
                      Open
                    </Link>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Resolved / completed */}
      <section className="card">
        <h2 className="text-base font-semibold text-slate-900">Completed work</h2>
        {resolved.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No completed complaints yet.</p>
        ) : (
          <ul className="mt-4 divide-y divide-slate-100">
            {resolved.map((complaint) => (
              <li key={complaint.complaint_id} className="flex items-center justify-between gap-3 py-3">
                <div className="min-w-0">
                  <Link href={`/complaints/${complaint.reference_number}`}
                        className="block truncate text-sm font-medium text-slate-800 hover:text-civic-700">
                    {complaint.title}
                  </Link>
                  <span className="text-xs text-slate-400">{complaint.reference_number}</span>
                </div>
                <StatusBadge status={complaint.status} />
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
