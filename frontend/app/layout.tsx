import type { Metadata } from "next";

import Navbar from "@/components/Navbar";
import { AuthProvider } from "@/lib/auth";

import "./globals.css";

export const metadata: Metadata = {
  title: "CivicEye - Report public problems",
  description:
    "CivicEye lets citizens report public infrastructure problems and organizations resolve them, with advisory AI assistance.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen">
        <AuthProvider>
          <Navbar />
          <main className="mx-auto w-full max-w-6xl px-4 py-8">{children}</main>
          <footer className="border-t border-slate-200 bg-white">
            <div className="mx-auto flex max-w-6xl flex-col gap-1 px-4 py-6 text-sm text-slate-500">
              <p>CivicEye pilot · Shikarpur, Sindh, Pakistan</p>
              <p>AI outputs are advisory. People make the final decisions.</p>
            </div>
          </footer>
        </AuthProvider>
      </body>
    </html>
  );
}
