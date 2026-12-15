"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

import { api, jsonBody } from "@/lib/api";

function ResetForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [token, setToken] = useState(params.get("token") ?? "");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [stage, setStage] = useState<"request" | "confirm">(params.get("token") ? "confirm" : "request");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function requestReset() {
    setBusy(true);
    setError(null);
    try {
      const result = await api<{ detail: string }>("/api/auth/password/forgot", {
        method: "POST",
        body: jsonBody({ email }),
      });
      setMessage(`${result.detail} Open your notifications for the reset link.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  async function confirmReset() {
    setBusy(true);
    setError(null);
    try {
      const result = await api<{ detail: string }>("/api/auth/password/reset", {
        method: "POST",
        body: jsonBody({ token, new_password: password }),
      });
      setMessage(result.detail);
      setTimeout(() => router.push("/login"), 1500);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <h1 className="text-2xl font-bold text-slate-900">Reset your password</h1>

      {stage === "request" ? (
        <div className="card mt-6 space-y-4">
          <div>
            <label className="label" htmlFor="email">Account email</label>
            <input id="email" className="input" type="email" value={email}
                   onChange={(e) => setEmail(e.target.value)} />
          </div>
          <button type="button" className="btn-primary w-full" disabled={busy || !email} onClick={requestReset}>
            Send reset instructions
          </button>
        </div>
      ) : (
        <div className="card mt-6 space-y-4">
          <div>
            <label className="label" htmlFor="token">Reset token</label>
            <input id="token" className="input" value={token} onChange={(e) => setToken(e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="password">New password</label>
            <input id="password" className="input" type="password" minLength={8} value={password}
                   onChange={(e) => setPassword(e.target.value)} />
          </div>
          <button type="button" className="btn-primary w-full" disabled={busy || !token || password.length < 8}
                  onClick={confirmReset}>
            Set new password
          </button>
        </div>
      )}

      {message ? <p className="mt-4 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{message}</p> : null}
      {error ? <p role="alert" className="mt-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p> : null}

      <p className="mt-4 text-center text-sm text-slate-500">
        <Link className="font-medium text-civic-700" href="/login">Back to sign in</Link>
      </p>
    </div>
  );
}

export default function ResetPage() {
  return (
    <Suspense fallback={<p className="text-sm text-slate-500">Loading…</p>}>
      <ResetForm />
    </Suspense>
  );
}
