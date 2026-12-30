import { useState } from "react";
import { Alert } from "../../components/ui/Alert";
import { formError } from "../../lib/forms";
import { BookingRows, StatusFilter } from "../bookings/BookingParts";
import type { BookingStatus } from "../bookings/hooks";
import { countByStatus } from "../bookings/status";
import { useAllBookings } from "./hooks";

/** Every booking on the platform. An admin opens one to see its history or cancel it. */
export function AdminBookingsPage() {
  const { data: bookings, error } = useAllBookings();
  const [status, setStatus] = useState<BookingStatus | null>(null);

  return (
    <section className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">All bookings</h2>
        <p className="mt-1 text-sm text-slate-600">
          Latest first. Open a booking to see its history, or to cancel it for a
          customer or provider.
        </p>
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
            emptyText="Bookings customers make will appear here."
          />
        </>
      )}
    </section>
  );
}
