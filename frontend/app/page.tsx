import Link from "next/link";

const STEPS = [
  { title: "Report", body: "Describe the problem, add a photo and drop a pin on the map." },
  { title: "Review", body: "The organization verifies the report and assigns it to the right department." },
  { title: "Resolve", body: "Staff fix the problem and upload resolution evidence for citizens to check." },
];

const FEATURES = [
  {
    title: "Complaints vs. incidents",
    body: "Many citizens can report one real-world problem. CivicEye keeps every report and groups them under a single incident for staff.",
  },
  {
    title: "Advisory AI",
    body: "Category suggestions, duplicate detection and severity recommendations support staff decisions and never act alone.",
  },
  {
    title: "Geographic insight",
    body: "An interactive public map and hotspot analysis show where problems keep recurring.",
  },
];

export default function HomePage() {
  return (
    <div className="space-y-16">
      <section className="grid items-center gap-10 md:grid-cols-2">
        <div>
          <p className="pill bg-civic-50 text-civic-800">Public problem reporting platform</p>
          <h1 className="mt-4 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
            See a problem in your city? Report it. Track it. Get it fixed.
          </h1>
          <p className="mt-4 text-lg text-slate-600">
            CivicEye connects citizens with the organizations responsible for roads, drainage, garbage,
            water supply and public property. Reporting is free for every citizen.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/register" className="btn-primary">Create a citizen account</Link>
            <Link href="/map" className="btn-secondary">Browse the public map</Link>
          </div>
        </div>
        <div className="grid gap-4">
          {STEPS.map((step, index) => (
            <div key={step.title} className="card flex items-start gap-4">
              <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-civic-600 font-bold text-white">
                {index + 1}
              </span>
              <div>
                <h2 className="font-semibold text-slate-900">{step.title}</h2>
                <p className="text-sm text-slate-600">{step.body}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="text-2xl font-bold text-slate-900">Built for accountability</h2>
        <div className="mt-6 grid gap-6 md:grid-cols-3">
          {FEATURES.map((feature) => (
            <div key={feature.title} className="card">
              <h3 className="font-semibold text-slate-900">{feature.title}</h3>
              <p className="mt-2 text-sm text-slate-600">{feature.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="card bg-civic-900 text-white">
        <h2 className="text-xl font-semibold">Organizations</h2>
        <p className="mt-2 max-w-2xl text-sm text-civic-100">
          Municipal committees, departments and community organizations can register to receive reports,
          assign work and monitor resolution performance. Subscription plans activate after the pilot review.
        </p>
        <Link href="/register?type=organization" className="btn-secondary mt-4">
          Register an organization
        </Link>
      </section>
    </div>
  );
}
