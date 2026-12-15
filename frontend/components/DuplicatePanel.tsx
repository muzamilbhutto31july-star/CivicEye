import type { DuplicateCandidate } from "@/lib/types";

export default function DuplicatePanel({
  candidates,
  onLink,
}: {
  candidates: DuplicateCandidate[];
  onLink?: (candidate: DuplicateCandidate) => void;
}) {
  return (
    <section className="card">
      <h3 className="text-base font-semibold text-slate-900">Possible duplicate reports</h3>
      <p className="mt-1 text-sm text-slate-500">
        AI suggestions only. Grouping complaints under one incident is always confirmed by staff.
      </p>
      {candidates.length === 0 ? (
        <p className="mt-4 text-sm text-slate-500">No similar reports were found.</p>
      ) : (
        <ul className="mt-4 space-y-3">
          {candidates.map((candidate) => (
            <li key={candidate.complaint_id} className="rounded-lg border border-slate-200 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-medium text-slate-800">{candidate.title}</p>
                <span className="pill bg-civic-50 text-civic-800">
                  match score {candidate.score.toFixed(0)} · {candidate.verdict.replace("_", " ").toLowerCase()}
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-500">
                {candidate.reference_number} · {candidate.components.distance_m.toFixed(0)} m away ·
                text similarity {candidate.components.text_similarity.toFixed(0)}%
              </p>
              {onLink ? (
                <button type="button" className="btn-secondary mt-2 !py-1.5 !text-xs" onClick={() => onLink(candidate)}>
                  Group under the same incident
                </button>
              ) : null}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
