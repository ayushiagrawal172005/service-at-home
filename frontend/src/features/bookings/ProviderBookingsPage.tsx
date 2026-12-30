import { useState } from "react";
import { Link } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { formError } from "../../lib/forms";
import { formatRupees } from "../../lib/money";
import { useOwnProvider } from "../provider/hooks";
import { BookingRows, StatusFilter } from "./BookingParts";
import { useBookings, type BookingStatus } from "./hooks";
import { countByStatus } from "./status";

/** A provider's bookings: a summary of their work, then every booking, new requests
 * first to answer. */
export function ProviderBookingsPage() {
  const { data: provider, isPending } = useOwnProvider();

  if (isPending) {
    return (
      <p role="status" className="text-sm text-slate-500">
        Loading…
      </p>
    );
  }
  if (!provider) {
    return (
      <Alert tone="notice">
        Set up your provider profile so customers can book you.{" "}
        <Link to="/provider/profile" className="font-semibold underline">
          Set it up now
        </Link>
      </Alert>
    );
  }
  return <ProviderBookings />;
}

function ProviderBookings() {
  const { data: bookings, error } = useBookings("provider");
  const [status, setStatus] = useState<BookingStatus | null>(null);

  if (error) return <Alert tone="error">{formError(error, [])}</Alert>;
  if (!bookings) return null;

  const counts = countByStatus(bookings);
  const earned = bookings
    .filter((booking) => booking.status === "completed")
    .reduce((sum, booking) => sum + (booking.provider_earning_paise ?? 0), 0);
  const summary = [
    { label: "New requests", value: String(counts.pending ?? 0) },
    {
      label: "Upcoming",
      value: String((counts.accepted ?? 0) + (counts.in_progress ?? 0)),
    },
    { label: "Completed", value: String(counts.completed ?? 0) },
    { label: "Earned", value: formatRupees(earned) },
  ];
  // New requests first, as they wait for an answer.
  const shown = bookings
    .filter((booking) => !status || booking.status === status)
    .sort(
      (first, second) =>
        Number(second.status === "pending") -
        Number(first.status === "pending"),
    );

  return (
    <section className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Bookings</h2>
        <p className="mt-1 text-sm text-slate-600">
          Accept new requests and keep customers updated as you work.
        </p>
      </div>
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {summary.map(({ label, value }) => (
          <div
            key={label}
            className="rounded-xl bg-white p-4 shadow-xs ring-1 ring-slate-200"
          >
            <dt className="text-xs font-medium text-slate-500">{label}</dt>
            <dd className="mt-1 text-xl font-bold text-slate-900">{value}</dd>
          </div>
        ))}
      </dl>
      <StatusFilter chosen={status} onChoose={setStatus} counts={counts} />
      <BookingRows
        bookings={shown}
        emptyText="Requests from customers will appear here."
      />
    </section>
  );
}
