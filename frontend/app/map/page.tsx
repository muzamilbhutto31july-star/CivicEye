"use client";

import { useEffect, useMemo, useState } from "react";

import MapCanvas from "@/components/MapCanvas";
import { api } from "@/lib/api";
import type { MapPoint } from "@/lib/types";

const SHIKARPUR = { lat: 27.955, lon: 68.638 };

const STATUS_COLORS: Record<string, string> = {
  SUBMITTED: "#64748b",
  UNDER_REVIEW: "#d97706",
  VERIFIED: "#0284c7",
  ASSIGNED: "#6366f1",
  IN_PROGRESS: "#2563eb",
  RESOLVED: "#059669",
  CLOSED: "#047857",
  REOPENED: "#ea580c",
};

export default function PublicMapPage() {
  const [points, setPoints] = useState<MapPoint[]>([]);
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [categoryFilter, setCategoryFilter] = useState("ALL");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<MapPoint[]>("/api/complaints/public/map")
      .then(setPoints)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load map data"));
  }, []);

  const statuses = useMemo(() => ["ALL", ...new Set(points.map((p) => p.status))], [points]);
  const categories = useMemo(() => ["ALL", ...new Set(points.map((p) => p.category_name))], [points]);

  const visible = points.filter(
    (p) =>
      (statusFilter === "ALL" || p.status === statusFilter) &&
      (categoryFilter === "ALL" || p.category_name === categoryFilter),
  );

  const mapPoints = visible.map((p) => ({
    lat: p.latitude,
    lon: p.longitude,
    label: `${p.title} (${p.reference_number} · ${p.status.replace(/_/g, " ").toLowerCase()} · ${p.category_name})`,
    color: STATUS_COLORS[p.status] ?? "#3385f7",
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Public problem map</h1>
        <p className="mt-1 text-sm text-slate-600">
          Publicly reported problems across the pilot area. Personal information is never shown.
        </p>
      </div>

      <div className="card grid gap-4 sm:grid-cols-2">
        <div>
          <label className="label" htmlFor="status">Filter by status</label>
          <select id="status" className="input" value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}>
            {statuses.map((status) => (
              <option key={status} value={status}>{status === "ALL" ? "All statuses" : status.replace(/_/g, " ").toLowerCase()}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="category">Filter by category</label>
          <select id="category" className="input" value={categoryFilter}
                  onChange={(e) => setCategoryFilter(e.target.value)}>
            {categories.map((category) => (
              <option key={category} value={category}>{category === "ALL" ? "All categories" : category}</option>
            ))}
          </select>
        </div>
      </div>

      {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}

      <div className="h-[560px]">
        <MapCanvas latitude={SHIKARPUR.lat} longitude={SHIKARPUR.lon} zoom={13} points={mapPoints} />
      </div>

      <p className="text-sm text-slate-500">
        Showing {visible.length} of {points.length} reported problems.
      </p>
    </div>
  );
}
