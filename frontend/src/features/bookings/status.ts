import type { Booking, BookingStatus } from "./hooks";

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
