import { CalendarDays, Inbox } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { TextField } from "../../components/ui/TextField";
import { formatMoment } from "../../lib/dates";
import { formError } from "../../lib/forms";
import { formatRupees } from "../../lib/money";
import {
  useMoveBooking,
  type Booking,
  type BookingAction,
  type BookingStatus,
} from "./hooks";
import { STATUSES } from "./status";

export function StatusBadge({ status }: { status: BookingStatus }) {
  const { label, colours } = STATUSES[status];
  return (
    <span
      className={`rounded-full px-2 py-0.5 text-xs font-medium whitespace-nowrap ring-1 ${colours}`}
    >
      {label}
    </span>
  );
}

const ACTIONS: Record<BookingAction, { label: string; isMain: boolean }> = {
  accept: { label: "Accept", isMain: true },
  start: { label: "Start work", isMain: true },
  complete: { label: "Mark as done", isMain: true },
  reject: { label: "Reject", isMain: false },
  cancel: { label: "Cancel booking", isMain: false },
};

/** Saying no asks for a reason first, so the other person knows why. */
const NEEDS_REASON: BookingAction[] = ["reject", "cancel"];

/** The buttons for what this person can do to the booking now, or only the `offered`
 * ones of those. */
export function BookingActions({
  booking,
  offered,
}: {
  booking: Booking;
  offered?: BookingAction[];
}) {
  const move = useMoveBooking(booking.id);
  const [asking, setAsking] = useState<BookingAction | null>(null);
  const [reason, setReason] = useState("");
  const actions = booking.actions.filter(
    (action) => !offered || offered.includes(action),
  );

  if (actions.length === 0) return null;

  function perform(action: BookingAction) {
    move.mutate({ action, reason }, { onSuccess: () => setAsking(null) });
  }

  return (
    <div className="space-y-3">
      {asking ? (
        <div className="space-y-3">
          <TextField
            label="Reason (optional)"
            name="reason"
            value={reason}
            maxLength={300}
            onChange={(event) => setReason(event.target.value)}
          />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={move.isPending}
              onClick={() => perform(asking)}
              className={`${BUTTON} bg-red-600 text-white hover:bg-red-700`}
            >
              {ACTIONS[asking].label}
            </button>
            <button
              type="button"
              onClick={() => setAsking(null)}
              className={`${BUTTON} text-slate-700 ring-1 ring-slate-300 hover:bg-slate-50`}
            >
              Keep booking
            </button>
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap gap-2">
          {actions.map((action) => (
            <button
              key={action}
              type="button"
              disabled={move.isPending}
              onClick={() =>
                NEEDS_REASON.includes(action)
                  ? setAsking(action)
                  : perform(action)
              }
              className={`${BUTTON} ${
                ACTIONS[action].isMain
                  ? "bg-brand-600 text-white shadow-sm hover:bg-brand-700"
                  : "text-red-700 ring-1 ring-red-200 hover:bg-red-50"
              }`}
            >
              {ACTIONS[action].label}
            </button>
          ))}
        </div>
      )}
      {move.error && (
        <p className="text-sm text-red-600">{formError(move.error, [])}</p>
      )}
    </div>
  );
}

const BUTTON =
  "rounded-lg px-3.5 py-2 text-sm font-semibold transition-colors disabled:opacity-60";

/** A list of bookings, each linking to its page. Providers see the customer and their
 * earning; customers see the provider and what they pay. */
export function BookingRows({
  bookings,
  asProvider,
}: {
  bookings: Booking[];
  asProvider: boolean;
}) {
  if (bookings.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
        <Inbox className="mx-auto size-8 text-slate-400" aria-hidden />
        <p className="mt-3 font-medium text-slate-900">No bookings here</p>
        <p className="mt-1 text-sm text-slate-600">
          {asProvider
            ? "Requests from customers will appear here."
            : "Services you book will appear here."}
        </p>
      </div>
    );
  }
  return (
    <ul className="divide-y divide-slate-200 overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
      {bookings.map((booking) => (
        <li key={booking.id} className="flex flex-wrap items-center gap-4 p-5">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <Link
                to={`/bookings/${booking.id}`}
                className="font-semibold text-slate-900 hover:text-brand-700"
              >
                {booking.service_title}
              </Link>
              <StatusBadge status={booking.status} />
            </div>
            <p className="mt-1 flex items-start gap-1.5 text-sm text-slate-600">
              <CalendarDays
                className="mt-0.5 size-4 shrink-0 text-slate-400"
                aria-hidden
              />
              <span>
                {formatMoment(booking.starts_at)} ·{" "}
                {asProvider
                  ? booking.customer_name
                  : booking.provider.display_name}
              </span>
            </p>
          </div>
          <p className="text-right text-sm">
            <span className="block font-semibold text-slate-900">
              {formatRupees(
                asProvider
                  ? (booking.provider_earning_paise ?? 0)
                  : booking.total_paise,
              )}
            </span>
            <span className="text-slate-500">
              {asProvider ? "you earn" : "total"}
            </span>
          </p>
          {asProvider && booking.status === "pending" && (
            <div className="w-full">
              {/* Saying yes or no is the decision here; the rest is on the booking's page. */}
              <BookingActions
                booking={booking}
                offered={["accept", "reject"]}
              />
            </div>
          )}
        </li>
      ))}
    </ul>
  );
}

/** Buttons that narrow a list to one status. */
export function StatusFilter({
  chosen,
  onChoose,
  counts,
}: {
  chosen: BookingStatus | null;
  onChoose: (status: BookingStatus | null) => void;
  counts: Partial<Record<BookingStatus, number>>;
}) {
  const choices: (BookingStatus | null)[] = [
    null,
    ...(Object.keys(STATUSES) as BookingStatus[]).filter(
      (status) => counts[status],
    ),
  ];
  return (
    <div
      role="group"
      aria-label="Show bookings"
      className="-mx-1 flex gap-1.5 overflow-x-auto px-1 pb-1"
    >
      {choices.map((status) => (
        <button
          key={status ?? "all"}
          type="button"
          aria-pressed={chosen === status}
          onClick={() => onChoose(status)}
          className={`shrink-0 rounded-full px-3 py-1.5 text-sm font-medium transition-colors ${
            chosen === status
              ? "bg-slate-900 text-white"
              : "bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-50"
          }`}
        >
          {status ? `${STATUSES[status].label} (${counts[status]})` : "All"}
        </button>
      ))}
    </div>
  );
}
