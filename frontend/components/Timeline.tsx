import { StatusBadge } from "@/components/StatusBadge";

export default function Timeline({
  entries,
}: {
  entries: { old_status: string | null; new_status: string; remarks: string | null; changed_at: string | null }[];
}) {
  if (entries.length === 0) {
    return <p className="text-sm text-slate-500">No activity recorded yet.</p>;
  }
  return (
    <ol className="space-y-4 border-l border-slate-200 pl-4">
      {entries.map((entry, index) => (
        <li key={index} className="relative">
          <span
            aria-hidden
            className="absolute -left-[21px] top-1.5 grid h-3 w-3 place-items-center rounded-full border-2 border-white bg-civic-500"
          />
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge status={entry.new_status} />
            <span className="text-xs text-slate-400">
              {entry.changed_at ? new Date(entry.changed_at).toLocaleString() : ""}
            </span>
          </div>
          {entry.remarks ? <p className="mt-1 text-sm text-slate-600">{entry.remarks}</p> : null}
        </li>
      ))}
    </ol>
  );
}
