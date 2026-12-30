import { Link } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { Panel } from "../../components/ui/Panel";
import { formError } from "../../lib/forms";
import { formatRupees } from "../../lib/money";
import type { BookingStatus } from "../bookings/hooks";
import { STATUSES } from "../bookings/status";
import { AuditEntries } from "./AdminAuditLogPage";
import { useAuditLog, useDashboard, type Dashboard } from "./hooks";

/** The platform at a glance (PRD 8.1): who is on it, what is booked and what it earns. */
export function AdminDashboardPage() {
  const { data: figures, error } = useDashboard();
  const { data: entries } = useAuditLog();

  if (error) return <Alert tone="error">{formError(error, [])}</Alert>;
  if (!figures) {
    return (
      <p role="status" className="text-sm text-slate-500">
        Loading…
      </p>
    );
  }
  return (
    <div className="space-y-6">
      {figures.pending_verifications > 0 && (
        <Alert tone="notice">
          {figures.pending_verifications} provider
          {figures.pending_verifications === 1 ? " is" : "s are"} waiting for
          verification.{" "}
          <Link to="/admin/providers" className="font-semibold underline">
            Review them
          </Link>
        </Alert>
      )}
      <Figures figures={figures} />
      <Panel title="Bookings" description="Every booking, by where it is now.">
        <BookingsByStatus counts={figures.bookings_by_status} />
      </Panel>
      <Panel title="Recent activity">
        {entries && <AuditEntries entries={entries.slice(0, 5)} />}
        <Link
          to="/admin/audit-log"
          className="mt-4 inline-block text-sm font-semibold text-brand-600 hover:text-brand-700"
        >
          See the full audit log
        </Link>
      </Panel>
    </div>
  );
}

function Figures({ figures }: { figures: Dashboard }) {
  const tiles = [
    { label: "Accounts", value: String(figures.users) },
    {
      label: "Verified providers",
      value: `${figures.verified_providers} of ${figures.providers}`,
    },
    { label: "Live services", value: String(figures.live_listings) },
    {
      label: "Completed bookings value",
      value: formatRupees(figures.completed_value_paise),
    },
    {
      label: "Commission earned",
      value: formatRupees(figures.commission_paise),
    },
    {
      label: "Waiting for verification",
      value: String(figures.pending_verifications),
    },
  ];
  return (
    <dl className="grid grid-cols-2 gap-3 lg:grid-cols-3">
      {tiles.map(({ label, value }) => (
        <div
          key={label}
          className="rounded-xl bg-white p-4 shadow-xs ring-1 ring-slate-200"
        >
          <dt className="text-xs font-medium text-slate-500">{label}</dt>
          <dd className="mt-1 text-xl font-bold text-slate-900">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function BookingsByStatus({
  counts,
}: {
  counts: Dashboard["bookings_by_status"];
}) {
  const total = Object.values(counts).reduce((sum, count) => sum + count, 0);
  return (
    <ul className="space-y-3">
      {(Object.keys(STATUSES) as BookingStatus[]).map((status) => {
        const count = counts[status] ?? 0;
        return (
          <li
            key={status}
            className="grid grid-cols-[7rem_1fr_2.5rem] items-center gap-3 text-sm"
          >
            <span className="text-slate-600">{STATUSES[status].label}</span>
            <span className="h-2 overflow-hidden rounded-full bg-slate-100">
              <span
                className="block h-full rounded-full bg-brand-500"
                style={{ width: `${total ? (count / total) * 100 : 0}%` }}
              />
            </span>
            <span className="text-right font-semibold text-slate-900">
              {count}
            </span>
          </li>
        );
      })}
    </ul>
  );
}
