import type { Booking, BookingStatus, Party } from "./hooks";

export const STATUSES: Record<
  BookingStatus,
  /** `happened` names the step in a booking's history. */
  { label: string; happened: string; colours: string }
> = {
  pending: {
    label: "Pending",
    happened: "Requested",
    colours: "bg-amber-50 text-amber-800 ring-amber-200",
  },
  accepted: {
    label: "Accepted",
    happened: "Accepted",
    colours: "bg-brand-50 text-brand-700 ring-brand-200",
  },
  in_progress: {
    label: "In progress",
    happened: "Work started",
    colours: "bg-sky-50 text-sky-700 ring-sky-200",
  },
  completed: {
    label: "Completed",
    happened: "Completed",
    colours: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  },
  rejected: {
    label: "Rejected",
    happened: "Rejected",
    colours: "bg-red-50 text-red-700 ring-red-200",
  },
  cancelled: {
    label: "Cancelled",
    happened: "Cancelled",
    colours: "bg-slate-100 text-slate-600 ring-slate-200",
  },
};

export function countByStatus(
  bookings: Booking[],
): Partial<Record<BookingStatus, number>> {
  const counts: Partial<Record<BookingStatus, number>> = {};
  for (const { status } of bookings) counts[status] = (counts[status] ?? 0) + 1;
  return counts;
}

/** The other people in a booking, as the viewer thinks of them. */
export function otherParty(booking: Booking): string {
  switch (booking.viewer) {
    case "customer":
      return booking.provider.display_name;
    case "provider":
      return booking.customer_name;
    case "admin":
      return `${booking.customer_name} → ${booking.provider.display_name}`;
  }
}

/** Where each person's list of bookings is. */
export const BOOKING_LISTS: Record<Party, { to: string; label: string }> = {
  customer: { to: "/bookings", label: "Your bookings" },
  provider: { to: "/provider/bookings", label: "Bookings with you" },
  admin: { to: "/admin/bookings", label: "All bookings" },
};
