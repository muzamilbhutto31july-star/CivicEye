"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { homePathFor, primaryRole, useAuth } from "@/lib/auth";

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
      const role = primaryRole(null);
      router.push(homePathFor(role));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <h1 className="text-2xl font-bold text-slate-900">Sign in to CivicEye</h1>
      <p className="mt-2 text-sm text-slate-600">
        Citizens, organization staff and platform administrators use the same sign-in form.
      </p>

      <form className="card mt-6 space-y-4" onSubmit={handleSubmit}>
        <div>
          <label className="label" htmlFor="email">Email</label>
          <input
            id="email"
            className="input"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </div>
        <div>
          <label className="label" htmlFor="password">Password</label>
          <input
            id="password"
            className="input"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </div>

        {error ? (
          <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>
        ) : null}

        <button type="submit" className="btn-primary w-full" disabled={busy}>
          {busy ? "Signing in..." : "Sign in"}
        </button>

        <p className="text-center text-sm text-slate-500">
          Forgot your password? <Link className="font-medium text-civic-700" href="/reset">Reset it</Link>
          {" · "}Unverified account? <Link className="font-medium text-civic-700" href="/verify">Verify email</Link>
        </p>
      </form>

      <div className="card mt-4 bg-slate-50 text-xs text-slate-600">
        <p className="font-semibold text-slate-700">Demo accounts (development seed)</p>
        <ul className="mt-2 space-y-1">
          <li>citizen@civiceyedemo.com / Citizen@123</li>
          <li>orgadmin@civiceyedemo.com / Org@123</li>
          <li>staff@civiceyedemo.com / Staff@123</li>
          <li>admin@civiceyedemo.com / Admin@123</li>
        </ul>
      </div>
    </div>
  );
}
