"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { useAuth } from "@/lib/auth";
import { api, jsonBody } from "@/lib/api";

type Mode = "citizen" | "organization";

export default function RegisterPage() {
  const { register, login } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("citizen");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [citizen, setCitizen] = useState({ full_name: "", email: "", password: "", phone: "", city: "Shikarpur" });
  const [org, setOrg] = useState({
    organization_name: "",
    organization_type: "GOVERNMENT",
    city: "Shikarpur",
    address: "",
    organization_email: "",
    admin_full_name: "",
    admin_email: "",
    admin_password: "",
  });

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (mode === "citizen") {
        await register({ ...citizen, account_type: "CITIZEN" });
        window.localStorage.setItem("civiceye.pending-email", citizen.email);
        await login(citizen.email, citizen.password);
        router.push("/dashboard");
      } else {
        await api("/api/organizations/register", {
          method: "POST",
          body: jsonBody({
            ...org,
            organization_email: org.organization_email || null,
          }),
        });
        await login(org.admin_email, org.admin_password);
        router.push("/org");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-xl">
      <h1 className="text-2xl font-bold text-slate-900">Join CivicEye</h1>
      <p className="mt-2 text-sm text-slate-600">
        Citizen accounts are free. Organizations register for review by the platform administrator.
      </p>

      <div className="mt-6 inline-flex rounded-lg border border-slate-200 bg-white p-1">
        {(["citizen", "organization"] as Mode[]).map((option) => (
          <button
            key={option}
            type="button"
            className={`rounded-md px-4 py-2 text-sm font-medium capitalize transition ${
              mode === option ? "bg-civic-600 text-white" : "text-slate-600 hover:bg-slate-100"
            }`}
            onClick={() => setMode(option)}
          >
            {option}
          </button>
        ))}
      </div>

      <form className="card mt-4 space-y-4" onSubmit={handleSubmit}>
        {mode === "citizen" ? (
          <>
            <div>
              <label className="label" htmlFor="full_name">Full name</label>
              <input id="full_name" className="input" required minLength={2}
                     value={citizen.full_name}
                     onChange={(e) => setCitizen({ ...citizen, full_name: e.target.value })} />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="email">Email</label>
                <input id="email" className="input" type="email" required
                       value={citizen.email}
                       onChange={(e) => setCitizen({ ...citizen, email: e.target.value })} />
              </div>
              <div>
                <label className="label" htmlFor="password">Password</label>
                <input id="password" className="input" type="password" required minLength={8}
                       value={citizen.password}
                       onChange={(e) => setCitizen({ ...citizen, password: e.target.value })} />
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="phone">Phone (optional)</label>
                <input id="phone" className="input"
                       value={citizen.phone}
                       onChange={(e) => setCitizen({ ...citizen, phone: e.target.value })} />
              </div>
              <div>
                <label className="label" htmlFor="city">City</label>
                <input id="city" className="input"
                       value={citizen.city}
                       onChange={(e) => setCitizen({ ...citizen, city: e.target.value })} />
              </div>
            </div>
          </>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="organization_name">Organization name</label>
                <input id="organization_name" className="input" required
                       value={org.organization_name}
                       onChange={(e) => setOrg({ ...org, organization_name: e.target.value })} />
              </div>
              <div>
                <label className="label" htmlFor="organization_type">Type</label>
                <select id="organization_type" className="input"
                        value={org.organization_type}
                        onChange={(e) => setOrg({ ...org, organization_type: e.target.value })}>
                  <option value="GOVERNMENT">Government</option>
                  <option value="NGO">NGO</option>
                  <option value="COMMUNITY">Community group</option>
                  <option value="PRIVATE">Private</option>
                </select>
              </div>
            </div>
            <div>
              <label className="label" htmlFor="address">Address</label>
              <input id="address" className="input"
                     value={org.address}
                     onChange={(e) => setOrg({ ...org, address: e.target.value })} />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="admin_full_name">Administrator name</label>
                <input id="admin_full_name" className="input" required
                       value={org.admin_full_name}
                       onChange={(e) => setOrg({ ...org, admin_full_name: e.target.value })} />
              </div>
              <div>
                <label className="label" htmlFor="admin_email">Administrator email</label>
                <input id="admin_email" className="input" type="email" required
                       value={org.admin_email}
                       onChange={(e) => setOrg({ ...org, admin_email: e.target.value })} />
              </div>
            </div>
            <div>
              <label className="label" htmlFor="admin_password">Administrator password</label>
              <input id="admin_password" className="input" type="password" required minLength={8}
                     value={org.admin_password}
                     onChange={(e) => setOrg({ ...org, admin_password: e.target.value })} />
            </div>
          </>
        )}

        {error ? (
          <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>
        ) : null}

        <button type="submit" className="btn-primary w-full" disabled={busy}>
          {busy ? "Creating account..." : mode === "citizen" ? "Create citizen account" : "Submit organization registration"}
        </button>

        <p className="text-center text-sm text-slate-500">
          Already registered? <Link className="font-medium text-civic-700" href="/login">Sign in</Link>
        </p>
      </form>
    </div>
  );
}
