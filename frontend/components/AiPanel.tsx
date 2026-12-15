export default function AiPanel({
  ai,
}: {
  ai: {
    classification: { predicted_category: string; confidence: number; explanation: string };
    severity: { severity_level: string; severity_score: number; explanation: string };
  } | null;
}) {
  if (!ai) {
    return (
      <section className="card">
        <h3 className="text-base font-semibold text-slate-900">AI analysis</h3>
        <p className="mt-2 text-sm text-slate-500">Analysis is not available for this complaint.</p>
      </section>
    );
  }
  return (
    <section className="card">
      <h3 className="text-base font-semibold text-slate-900">AI analysis</h3>
      <p className="mt-1 text-xs uppercase tracking-wide text-slate-400">advisory only</p>

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <div className="rounded-lg bg-civic-50 p-4">
          <p className="text-xs font-medium text-civic-700">Suggested category</p>
          <p className="mt-1 font-semibold text-civic-900">{ai.classification.predicted_category}</p>
          <p className="mt-1 text-xs text-civic-700">
            confidence {ai.classification.confidence.toFixed(0)}%
          </p>
        </div>
        <div className="rounded-lg bg-amber-50 p-4">
          <p className="text-xs font-medium text-amber-700">Recommended severity</p>
          <p className="mt-1 font-semibold text-amber-900">{ai.severity.severity_level}</p>
          <p className="mt-1 text-xs text-amber-700">score {ai.severity.severity_score.toFixed(0)}/100</p>
        </div>
      </div>

      <ul className="mt-4 list-disc space-y-1 pl-5 text-sm text-slate-600">
        <li>{ai.classification.explanation}</li>
        <li>{ai.severity.explanation}</li>
      </ul>
    </section>
  );
}
