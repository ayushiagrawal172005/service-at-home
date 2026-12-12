import { Alert } from "../../components/ui/Alert";
import { Panel } from "../../components/ui/Panel";
import { formatMoment } from "../../lib/dates";
import { formError } from "../../lib/forms";
import { useAuditLog, type AuditAction, type AuditEntry } from "./hooks";

const ACTIONS: Record<AuditAction, string> = {
  "provider.approve": "Approved provider",
  "provider.reject": "Rejected provider",
  "provider.suspend": "Suspended provider",
  "category.create": "Added category",
  "category.update": "Changed category",
  "user.suspend": "Suspended account",
  "user.activate": "Activated account",
  "booking.cancel": "Cancelled booking",
};

/** Every recent admin action, so the team can see who changed what. */
export function AdminAuditLogPage() {
  const { data: entries, error } = useAuditLog();
  return (
    <Panel
      title="Audit log"
      description="The latest 100 actions taken by administrators, newest first."
    >
      {error && <Alert tone="error">{formError(error, [])}</Alert>}
      {entries && <AuditEntries entries={entries} />}
    </Panel>
  );
}

export function AuditEntries({ entries }: { entries: AuditEntry[] }) {
  if (entries.length === 0) {
    return <p className="text-sm text-slate-500">No admin actions yet.</p>;
  }
  return (
    <ul className="divide-y divide-slate-100">
      {entries.map((entry) => (
        <li
          key={entry.id}
          className="flex flex-wrap items-baseline gap-x-3 py-3 first:pt-0 last:pb-0"
        >
          <p className="min-w-0 flex-1 text-sm text-slate-900">
            <span className="font-medium">{ACTIONS[entry.action]}</span>{" "}
            <span className="text-slate-600">{entry.details}</span>
          </p>
          <p className="text-xs text-slate-500">
            {entry.admin_name} · {formatMoment(entry.at)}
          </p>
        </li>
      ))}
    </ul>
  );
}
