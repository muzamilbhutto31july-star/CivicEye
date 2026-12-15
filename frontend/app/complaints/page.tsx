"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { PriorityBadge, StatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";
import type { ComplaintSummary } from "@/lib/types";

export default function ComplaintsPage() {
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<ComplaintSummary[]>("/api/complaints")
      .then(setComplaints)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load complaints"));
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">My complaints</h1>
      {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}

      {complaints.length === 0 ? (
        <p className="card text-sm text-slate-500">
          Nothing here yet. <Link className="text-civic-700" href="/report">Report a problem</Link> to get started.
        </p>
      ) : (
        <ul className="grid gap-4 md:grid-cols-2">
          {complaints.map((complaint) => (
            <li key={complaint.complaint_id} className="card">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <Link href={`/complaints/${complaint.reference_number}`}
                        className="block truncate font-semibold text-slate-900 hover:text-civic-700">
                    {complaint.title}
                  </Link>
                  <p className="mt-1 text-xs text-slate-400">{complaint.reference_number}</p>
                </div>
                <StatusBadge status={complaint.status} />
              </div>
              <div className="mt-3 flex items-center gap-2">
                <PriorityBadge priority={complaint.priority} />
                <span className="text-xs text-slate-400">
                  {complaint.created_at ? new Date(complaint.created_at).toLocaleDateString() : ""}
                </span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
