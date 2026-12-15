"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

import { api, jsonBody } from "@/lib/api";

function VerifyForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [token, setToken] = useState(params.get("token") ?? "");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function confirm() {
    setBusy(true);
    setError(null);
    try {
      const result = await api<{ detail: string }>("/api/auth/verify", {
        method: "POST",
        body: jsonBody({ token }),
      });
      setMessage(result.detail);
      setTimeout(() => router.push("/login"), 1200);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed");
    } finally {
      setBusy(false);
    }
  }

  async function resend() {
    setBusy(true);
    setError(null);
    try {
      const result = await api<{ detail: string }>("/api/auth/verify/request", {
        method: "POST",
        body: jsonBody({ email: window.localStorage.getItem("civiceye.pending-email") ?? "" }),
      });
      setMessage(`${result.detail} Check your notifications for the link.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resend verification");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <h1 className="text-2xl font-bold text-slate-900">Verify your email</h1>
      <p className="mt-2 text-sm text-slate-600">
        Paste the verification token you received, or request new instructions.
      </p>
      <div className="card mt-6 space-y-4">
        <div>
          <label className="label" htmlFor="token">Verification token</label>
          <input id="token" className="input" value={token} onChange={(e) => setToken(e.target.value)} />
        </div>
        {message ? <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{message}</p> : null}
        {error ? <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}
        <div className="flex gap-2">
          <button type="button" className="btn-primary flex-1" disabled={busy || !token} onClick={confirm}>
            Verify account
          </button>
          <button type="button" className="btn-secondary flex-1" disabled={busy} onClick={resend}>
            Resend instructions
          </button>
        </div>
      </div>
    </div>
  );
}

export default function VerifyPage() {
  return (
    <Suspense fallback={<p className="text-sm text-slate-500">Loading…</p>}>
      <VerifyForm />
    </Suspense>
  );
}
