"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { homePathFor, primaryRole, useAuth } from "@/lib/auth";

const CITIZEN_LINKS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/report", label: "Report a Problem" },
  { href: "/complaints", label: "My Complaints" },
  { href: "/map", label: "Public Map" },
];

const ORG_LINKS = [
  { href: "/org", label: "Organization Dashboard" },
  { href: "/map", label: "Public Map" },
];

const STAFF_LINKS = [
  { href: "/staff", label: "Staff Dashboard" },
  { href: "/map", label: "Public Map" },
];

const ADMIN_LINKS = [
  { href: "/admin", label: "Platform Admin" },
  { href: "/map", label: "Public Map" },
];

export default function Navbar() {
  const { user, logout, loading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const role = primaryRole(user);
  const links = role === "SUPER_ADMIN" ? ADMIN_LINKS : role === "CITIZEN" ? CITIZEN_LINKS : role === "STAFF" ? STAFF_LINKS : ORG_LINKS;

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur">
      <nav className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4">
        <Link href="/" className="flex items-center gap-2 font-bold text-civic-800">
          <span aria-hidden className="grid h-8 w-8 place-items-center rounded-lg bg-civic-600 text-white">CE</span>
          CivicEye
        </Link>

        {user ? (
          <div className="hidden flex-1 items-center gap-1 md:flex">
            {links.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className={`rounded-lg px-3 py-2 text-sm font-medium transition ${
                  pathname === link.href
                    ? "bg-civic-50 text-civic-800"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                {link.label}
              </Link>
            ))}
          </div>
        ) : (
          <div className="flex-1" />
        )}

        {loading ? null : user ? (
          <div className="flex items-center gap-3">
            <span className="hidden text-sm text-slate-500 sm:block">
              {user.full_name} · {role.replace("_", " ")}
            </span>
            <button
              type="button"
              className="btn-secondary !py-2"
              onClick={() => {
                logout();
                router.push("/");
              }}
            >
              Sign out
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <Link href="/login" className="btn-secondary !py-2">Sign in</Link>
            <Link href="/register" className="btn-primary !py-2">Create account</Link>
          </div>
        )}
      </nav>

      {user ? (
        <div className="flex gap-1 overflow-x-auto border-t border-slate-100 px-4 py-2 md:hidden">
          {links.map((link) => (
            <Link key={link.href} href={link.href} className="pill bg-slate-100 whitespace-nowrap text-slate-700">
              {link.label}
            </Link>
          ))}
        </div>
      ) : null}
    </header>
  );
}
