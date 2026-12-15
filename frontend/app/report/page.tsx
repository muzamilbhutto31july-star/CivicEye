"use client";

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import MapCanvas from "@/components/MapCanvas";
import AiPanel from "@/components/AiPanel";
import { useAuth } from "@/lib/auth";
import { api, jsonBody } from "@/lib/api";
import type { Category, ComplaintDetail } from "@/lib/types";

const SHIKARPUR = { lat: 27.955, lon: 68.638 };

export default function ReportPage() {
  const { user, loading } = useAuth();
  const router = useRouter();

  const [categories, setCategories] = useState<Category[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [categoryId, setCategoryId] = useState<string>("");
  const [position, setPosition] = useState(SHIKARPUR);
  const [address, setAddress] = useState("");
  const [useGeolocation, setUseGeolocation] = useState(false);
  const [result, setResult] = useState<ComplaintDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<Category[]>("/api/categories")
      .then((rows) => {
        setCategories(rows);
        setCategoryId(String(rows[0]?.category_id ?? ""));
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load categories"));
  }, []);

  useEffect(() => {
    if (!useGeolocation || !navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => setPosition({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
      () => setError("Could not read your location. You can pin it on the map instead."),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  }, [useGeolocation]);

  const mapPoints = useMemo(() => [{ lat: position.lat, lon: position.lon, label: "Selected location" }], [position]);

  useEffect(() => {
    if (!loading && !user) router.push("/login");
  }, [loading, user, router]);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const payload = {
        title,
        description,
        category_id: categoryId ? Number(categoryId) : null,
        location: { latitude: position.lat, longitude: position.lon, address: address || null },
      };
      const created = await api<ComplaintDetail>("/api/complaints", {
        method: "POST",
        body: jsonBody(payload),
      });
      setResult(created);
      setTitle("");
      setDescription("");
      setAddress("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submission failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Report a public problem</h1>
        <p className="mt-1 text-sm text-slate-600">
          Describe the issue, choose a category and drop a pin where the problem is located.
        </p>
      </div>

      <form className="grid gap-6 lg:grid-cols-2" onSubmit={handleSubmit}>
        <div className="card space-y-4">
          <div>
            <label className="label" htmlFor="title">Title</label>
            <input id="title" className="input" required minLength={5} maxLength={200}
                   placeholder="Blocked drainage near the main market"
                   value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>

          <div>
            <label className="label" htmlFor="description">What is the problem?</label>
            <textarea id="description" className="input min-h-32" required minLength={10}
                      placeholder="Describe what you see, how long it has been there and who it affects."
                      value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>

          <div>
            <label className="label" htmlFor="category">Category</label>
            <select id="category" className="input" value={categoryId}
                    onChange={(e) => setCategoryId(e.target.value)}>
              {categories.map((category) => (
                <option key={category.category_id} value={category.category_id}>
                  {category.category_name}
                </option>
              ))}
            </select>
          </div>

          <label className="flex items-center gap-2 text-sm text-slate-600">
            <input type="checkbox" checked={useGeolocation}
                   onChange={(e) => setUseGeolocation(e.target.checked)} />
            Use my current location (you can correct it on the map)
          </label>

          <button type="submit" className="btn-primary w-full" disabled={busy || !user}>
            {busy ? "Submitting..." : "Submit report"}
          </button>

          {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}
        </div>

        <div className="card flex flex-col gap-3">
          <div>
            <label className="label" htmlFor="address">Location description (optional)</label>
            <input id="address" className="input" placeholder="Main Bazaar, near the hospital gate"
                   value={address} onChange={(e) => setAddress(e.target.value)} />
          </div>
          <p className="text-xs text-slate-500">
            Click the map to pin the exact problem location. Only the problem location is stored.
          </p>
          <div className="min-h-[320px] flex-1">
            <MapCanvas latitude={position.lat} longitude={position.lon} points={mapPoints} pickable
                       onPick={(lat, lon) => setPosition({ lat, lon })} />
          </div>
          <p className="text-xs text-slate-500">
            Selected coordinates: {position.lat.toFixed(5)}, {position.lon.toFixed(5)}
          </p>
        </div>
      </form>

      {result ? (
        <div className="space-y-6">
          <section className="card border-emerald-200 bg-emerald-50">
            <h2 className="font-semibold text-emerald-900">Report submitted</h2>
            <p className="mt-1 text-sm text-emerald-800">
              Your reference number is <strong>{result.reference_number}</strong>. Keep it to track progress.
            </p>
          </section>
          <AiPanel ai={result.ai} />
        </div>
      ) : null}
    </div>
  );
}
