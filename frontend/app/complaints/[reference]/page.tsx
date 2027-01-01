"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import AiPanel from "@/components/AiPanel";
import DuplicatePanel from "@/components/DuplicatePanel";
import MapCanvas from "@/components/MapCanvas";
import Timeline from "@/components/Timeline";
import { PriorityBadge, StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/lib/auth";
import { api, jsonBody } from "@/lib/api";
import type { ComplaintDetail, DepartmentInfo } from "@/lib/types";

const STAFF_ACTIONS: Record<string, string[]> = {
  ORG_ADMIN: ["UNDER_REVIEW", "VERIFIED", "REJECTED", "IN_PROGRESS", "RESOLVED", "CLOSED"],
  STAFF: ["IN_PROGRESS", "RESOLVED"],
  SUPER_ADMIN: ["UNDER_REVIEW", "VERIFIED", "REJECTED", "IN_PROGRESS", "RESOLVED", "CLOSED"],
};

export default function ComplaintDetailPage() {
  const params = useParams<{ reference: string }>();
  const reference = params?.reference ?? "";
  const router = useRouter();
  const { user } = useAuth();

  const [complaint, setComplaint] = useState<ComplaintDetail | null>(null);
  const [departments, setDepartments] = useState<DepartmentInfo[]>([]);
  const [departmentId, setDepartmentId] = useState("");
  const [remarks, setRemarks] = useState("");
  const [rejectionReason, setRejectionReason] = useState("");
  const [rating, setRating] = useState(5);
  const [comments, setComments] = useState("");
  const [noteBody, setNoteBody] = useState("");
  const [editTitle, setEditTitle] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [withdrawReason, setWithdrawReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const roles = user?.roles.map((role) => role.role_name) ?? [];
  const isStaff = roles.some((role) => ["ORG_ADMIN", "SUPER_ADMIN"].includes(role));

  const load = useCallback(async () => {
    try {
      const detail = await api<ComplaintDetail>(`/api/complaints/${reference}`);
      setComplaint(detail);
      if (roles.some((role) => ["ORG_ADMIN", "SUPER_ADMIN"].includes(role))) {
        const deps = await api<DepartmentInfo[]>(`/api/complaints/${reference}/departments`);
        setDepartments(deps);
        setDepartmentId(deps.find((d) => !d.already_assigned)?.department_id ?? "");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load complaint");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reference, user?.user_id]);

  useEffect(() => {
    if (user) void load();
  }, [load, user]);

  async function transition(status: string) {
    try {
      await api(`/api/complaints/${reference}/status`, {
        method: "PATCH",
        body: jsonBody({ status, remarks: status === "REJECTED" ? rejectionReason || "Invalid report" : remarks || null }),
      });
      setNotice(`Status updated to ${status}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  }

  async function assign() {
    try {
      await api(`/api/complaints/${reference}/assign`, {
        method: "POST",
        body: jsonBody({ department_id: departmentId }),
      });
      setNotice("Complaint assigned to department.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Assignment failed");
    }
  }

  async function linkIncident(candidate: { reference_number: string }) {
    try {
      const payload = complaint?.incident_id
        ? { incident_id: complaint.incident_id }
        : { incident_title: complaint?.title ?? "Recurring problem" };
      await api(`/api/complaints/${candidate.reference_number}/incident`, {
        method: "POST",
        body: jsonBody(payload),
      });
      setNotice(`Report ${candidate.reference_number} grouped with this complaint's incident.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Grouping failed");
    }
  }

  async function uploadEvidence(file: File, imageType: "BEFORE" | "AFTER") {
    try {
      const form = new FormData();
      form.append("image", file);
      form.append("image_type", imageType);
      const token = (await import("@/lib/api")).getToken();
      const response = await fetch(
        `${(await import("@/lib/api")).API_BASE}/api/complaints/${reference}/images`,
        { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: form },
      );
      if (!response.ok) throw new Error(((await response.json())?.detail) ?? "Upload failed");
      setNotice(imageType === "AFTER" ? "Resolution evidence uploaded." : "Photograph attached.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    }
  }

  async function saveEdits() {
    try {
      await api(`/api/complaints/${reference}`, {
        method: "PUT",
        body: jsonBody({
          title: editTitle || undefined,
          description: editDescription || undefined,
        }),
      });
      setNotice("Complaint updated.");
      setEditTitle("");
      setEditDescription("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Edit failed");
    }
  }

  async function withdraw() {
    try {
      await api(`/api/complaints/${reference}/withdraw`, {
        method: "POST",
        body: jsonBody({ reason: withdrawReason || null }),
      });
      setNotice("Complaint withdrawn.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Withdrawal failed");
    }
  }

  async function addNote() {
    try {
      await api(`/api/complaints/${reference}/notes`, {
        method: "POST",
        body: jsonBody({ body: noteBody }),
      });
      setNoteBody("");
      setNotice("Internal note added.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add note");
    }
  }

  async function submitFeedback() {
    try {
      await api(`/api/complaints/${reference}/feedback`, {
        method: "POST",
        body: jsonBody({ rating, comments: comments || null }),
      });
      setNotice("Thanks for your feedback.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Feedback failed");
    }
  }

  async function reopen() {
    try {
      await api(`/api/complaints/${reference}/reopen`, { method: "POST" });
      setNotice("Reopen request recorded. Staff will review it.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reopen failed");
    }
  }

  if (!user) {
    router.push("/login");
    return null;
  }

  if (!complaint) {
    return (
      <div className="space-y-4">
        <Link href="/complaints" className="text-sm text-civic-700">← Back to my complaints</Link>
        {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : (
          <p className="text-sm text-slate-500">Loading complaint…</p>
        )}
      </div>
    );
  }

  const staffActions = roles.flatMap((role) => STAFF_ACTIONS[role] ?? []);
  const canFeedback = complaint.is_own && ["RESOLVED", "CLOSED"].includes(complaint.status);
  const canReopen = complaint.is_own && complaint.status === "RESOLVED";

  return (
    <div className="space-y-6">
      <Link href={isStaff ? "/org" : "/complaints"} className="text-sm text-civic-700">
        ← Back
      </Link>

      {notice ? <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p> : null}
      {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}

      <div className="grid gap-6 lg:grid-cols-3">
        <section className="card space-y-4 lg:col-span-2">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h1 className="text-xl font-bold text-slate-900">{complaint.title}</h1>
              <p className="mt-1 text-xs text-slate-400">
                {complaint.reference_number} · {complaint.category_name}
              </p>
            </div>
            <div className="flex gap-2">
              <StatusBadge status={complaint.status} />
              <PriorityBadge priority={complaint.priority} />
            </div>
          </div>

          <p className="whitespace-pre-line text-sm text-slate-700">{complaint.description}</p>

          {complaint.location ? (
            <div className="h-72">
              <MapCanvas latitude={complaint.location.latitude}
                         longitude={complaint.location.longitude} zoom={16}
                         points={[{ lat: complaint.location.latitude, lon: complaint.location.longitude,
                                    label: complaint.title }]} />
            </div>
          ) : null}

          {complaint.incident_id ? (
            <p className="text-xs text-slate-500">
              Grouped under incident {complaint.incident_id}.
            </p>
          ) : null}

          {isStaff ? (
            <div className="space-y-4 rounded-xl bg-slate-50 p-4">
              <h2 className="text-sm font-semibold text-slate-800">Organization actions</h2>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label" htmlFor="remarks">Progress remarks</label>
                  <input id="remarks" className="input" value={remarks}
                         onChange={(e) => setRemarks(e.target.value)}
                         placeholder="Optional note stored with the status change" />
                </div>
                <div>
                  <label className="label" htmlFor="rejection">Rejection reason (if rejecting)</label>
                  <input id="rejection" className="input" value={rejectionReason}
                         onChange={(e) => setRejectionReason(e.target.value)}
                         placeholder="Why this report is invalid or out of scope" />
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                {Array.from(new Set(staffActions)).map((status) => (
                  <button key={status} type="button" className="btn-secondary !py-2 !text-xs"
                          onClick={() => transition(status)}>
                    Mark {status.replace(/_/g, " ").toLowerCase()}
                  </button>
                ))}
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label" htmlFor="department">Assign to department</label>
                  <select id="department" className="input" value={departmentId}
                          onChange={(e) => setDepartmentId(e.target.value)}>
                    {departments.map((department) => (
                      <option key={department.department_id} value={department.department_id}>
                        {department.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="flex items-end">
                  <button type="button" className="btn-primary w-full" disabled={!departmentId} onClick={assign}>
                    Assign complaint
                  </button>
                </div>
              </div>
            </div>
          ) : null}

          {complaint.is_own && complaint.status === "SUBMITTED" ? (
            <div className="space-y-4 rounded-xl bg-slate-50 p-4">
              <h2 className="text-sm font-semibold text-slate-800">Edit or withdraw this report</h2>
              <p className="text-xs text-slate-500">
                Reports can only be edited while they are still in Submitted status.
              </p>
              <div className="grid gap-3">
                <div>
                  <label className="label" htmlFor="edit-title">New title</label>
                  <input id="edit-title" className="input" value={editTitle}
                         placeholder={complaint.title}
                         onChange={(e) => setEditTitle(e.target.value)} />
                </div>
                <div>
                  <label className="label" htmlFor="edit-desc">New description</label>
                  <textarea id="edit-desc" className="input min-h-24" value={editDescription}
                            placeholder={complaint.description}
                            onChange={(e) => setEditDescription(e.target.value)} />
                </div>
                <div className="flex flex-wrap gap-2">
                  <button type="button" className="btn-primary" disabled={!editTitle && !editDescription}
                          onClick={saveEdits}>
                    Save changes
                  </button>
                  <button type="button" className="btn-secondary" disabled={!withdrawReason}
                          onClick={withdraw}>
                    Withdraw report
                  </button>
                </div>
                <div>
                  <label className="label" htmlFor="withdraw-reason">Withdrawal reason (optional)</label>
                  <input id="withdraw-reason" className="input" value={withdrawReason}
                         placeholder="Reported by mistake"
                         onChange={(e) => setWithdrawReason(e.target.value)} />
                </div>
              </div>
            </div>
          ) : null}

          {complaint.is_own || roles.some((role) => ["ORG_ADMIN", "STAFF", "SUPER_ADMIN"].includes(role)) ? (
            <div className="space-y-3 rounded-xl bg-slate-50 p-4">
              <h2 className="text-sm font-semibold text-slate-800">
                {roles.some((role) => ["ORG_ADMIN", "STAFF", "SUPER_ADMIN"].includes(role))
                  ? "Photographs and resolution evidence"
                  : "Attach a photograph"}
              </h2>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="label" htmlFor="upload-before">Problem photograph (before)</label>
                  <input id="upload-before" className="input" type="file" accept="image/jpeg,image/png,image/webp"
                         onChange={(e) => { const file = e.target.files?.[0]; if (file) void uploadEvidence(file, "BEFORE"); }} />
                </div>
                {roles.some((role) => ["ORG_ADMIN", "STAFF", "SUPER_ADMIN"].includes(role)) ? (
                  <div>
                    <label className="label" htmlFor="upload-after">Resolution evidence (after)</label>
                    <input id="upload-after" className="input" type="file" accept="image/jpeg,image/png,image/webp"
                           onChange={(e) => { const file = e.target.files?.[0]; if (file) void uploadEvidence(file, "AFTER"); }} />
                  </div>
                ) : null}
              </div>
              {complaint.evidence.length > 0 ? (
                <ul className="mt-3 grid gap-3 sm:grid-cols-2">
                  {complaint.evidence.map((item, index) => (
                    <li key={index} className="rounded-lg overflow-hidden border border-slate-200">
                      <img
                        src={`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}${item.image_url}`}
                        alt={`${item.image_type ?? "photo"} evidence`}
                        className="w-full h-40 object-cover bg-slate-100"
                        onError={(e) => {
                          (e.target as HTMLImageElement).style.display = "none";
                        }}
                      />
                      <div className="px-3 py-2 bg-slate-50 text-xs text-slate-500 flex items-center justify-between">
                        <span>{item.image_type ?? "OTHER"}</span>
                        <a className="text-civic-700 font-medium"
                           href={`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}${item.image_url}`}
                           target="_blank" rel="noreferrer">
                          View full size
                        </a>
                      </div>
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>
          ) : null}

          {canFeedback || canReopen ? (
            <div className="space-y-4 rounded-xl bg-slate-50 p-4">
              <h2 className="text-sm font-semibold text-slate-800">Resolution check</h2>
              {canFeedback ? (
                <div className="grid gap-3 sm:grid-cols-[auto_1fr_auto] sm:items-end">
                  <div>
                    <label className="label" htmlFor="rating">Rating</label>
                    <select id="rating" className="input" value={rating}
                            onChange={(e) => setRating(Number(e.target.value))}>
                      {[5, 4, 3, 2, 1].map((value) => (
                        <option key={value} value={value}>{value} / 5</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="label" htmlFor="comments">Comment</label>
                    <input id="comments" className="input" value={comments}
                           onChange={(e) => setComments(e.target.value)}
                           placeholder="How was the resolution handled?" />
                  </div>
                  <button type="button" className="btn-primary" onClick={submitFeedback}>Send feedback</button>
                </div>
              ) : null}
              {canReopen ? (
                <button type="button" className="btn-secondary" onClick={reopen}>
                  The problem still exists, reopen this complaint
                </button>
              ) : null}
            </div>
          ) : null}
        </section>

        <div className="space-y-6">
          <AiPanel ai={complaint.ai} />
          <DuplicatePanel candidates={complaint.duplicates} onLink={isStaff ? linkIncident : undefined} />
          {roles.some((role) => ["ORG_ADMIN", "STAFF", "SUPER_ADMIN"].includes(role)) ? (
            <section className="card">
              <h2 className="text-base font-semibold text-slate-900">Internal notes</h2>
              <p className="mt-1 text-xs text-slate-500">Not visible to citizens.</p>
              <ul className="mt-3 space-y-2">
                {complaint.internal_notes.map((note) => (
                  <li key={note.note_id} className="rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
                    {note.body}
                    <span className="mt-1 block text-xs text-slate-400">
                      {note.created_at ? new Date(note.created_at).toLocaleString() : ""}
                    </span>
                  </li>
                ))}
                {complaint.internal_notes.length === 0 ? (
                  <li className="text-sm text-slate-500">No notes yet.</li>
                ) : null}
              </ul>
              <textarea className="input mt-3 min-h-20" value={noteBody}
                        placeholder="Add an internal remark for your organization"
                        onChange={(e) => setNoteBody(e.target.value)} />
              <button type="button" className="btn-secondary mt-2 !py-2" disabled={noteBody.length < 2}
                      onClick={addNote}>
                Add note
              </button>
            </section>
          ) : null}

          <section className="card">
            <h2 className="text-base font-semibold text-slate-900">Progress history</h2>
            <div className="mt-4">
              <Timeline entries={complaint.history} />
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
