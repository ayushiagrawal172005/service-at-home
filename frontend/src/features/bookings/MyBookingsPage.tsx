import { useState } from "react";
import { Link } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { formError } from "../../lib/forms";
import { BookingRows, StatusFilter } from "./BookingParts";
import { useBookings, type BookingStatus } from "./hooks";
import { countByStatus } from "./status";

/** The services a customer has booked, latest first. */
export function MyBookingsPage() {
  const { data: bookings, error } = useBookings("customer");
  const [status, setStatus] = useState<BookingStatus | null>(null);

  return (
    <div className="flex-1 bg-slate-50">
      <div className="mx-auto max-w-5xl space-y-6 px-4 py-10 sm:px-6 sm:py-14">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Your bookings
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Services you have booked, latest first.
            </p>
          </div>
          <Link
            to="/search"
            className="text-sm font-semibold text-brand-600 hover:text-brand-700"
          >
            Book another service
          </Link>
        </div>
        {error && <Alert tone="error">{formError(error, [])}</Alert>}
        {bookings && (
          <>
            <StatusFilter
              chosen={status}
              onChoose={setStatus}
              counts={countByStatus(bookings)}
            />
            <BookingRows
              bookings={bookings.filter(
                (booking) => !status || booking.status === status,
              )}
              emptyText="Services you book will appear here."
            />
          </>
        )}
      </div>
    </div>
  );
}
