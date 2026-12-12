import { CalendarDays, ChevronLeft, MapPin, StickyNote } from "lucide-react";
import type { ReactNode } from "react";
import { Link, useLocation, useParams } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { formatMoment } from "../../lib/dates";
import { formatRupees } from "../../lib/money";
import { PriceBreakdown } from "../listings/PriceBreakdown";
import { BookingActions, StatusBadge } from "./BookingParts";
import { useBooking, type Booking } from "./hooks";
import { STATUSES } from "./status";

/** What the booking form passes on, to thank the customer. */
export interface BookingRedirect {
  justRequested?: boolean;
}

/** One booking, as the customer, the provider or an administrator sees it. */
export function BookingPage() {
  const { bookingId = "" } = useParams();
  const { data: booking } = useBooking(bookingId);
  const redirect = useLocation().state as BookingRedirect | null;

  if (!booking) {
    return (
      <p role="status" className="py-28 text-center text-sm text-slate-500">
        Loading…
      </p>
    );
  }

  // Only the provider and administrators are shown the provider's earning.
  const asProvider = booking.provider_earning_paise !== null;
  return (
    <div className="flex-1 bg-slate-50">
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-12">
        <Link
          to={asProvider ? "/provider/bookings" : "/bookings"}
          className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-900"
        >
          <ChevronLeft className="size-4" aria-hidden />
          {asProvider ? "Bookings with you" : "Your bookings"}
        </Link>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            {booking.service_title}
          </h1>
          <StatusBadge status={booking.status} />
        </div>
        <p className="mt-1 text-sm text-slate-600">
          Booking #{booking.id} ·{" "}
          {asProvider
            ? `for ${booking.customer_name}`
            : `with ${booking.provider.display_name}`}
        </p>
        {redirect?.justRequested && (
          <div className="mt-6">
            <Alert tone="success">
              Request sent. {booking.provider.display_name} will accept or
              reject it, and you will see the answer here.
            </Alert>
          </div>
        )}
        <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_22rem]">
          <div className="space-y-6">
            <section className="space-y-4 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
              <Detail Icon={CalendarDays} label="When">
                {formatMoment(booking.starts_at)} to{" "}
                {formatMoment(booking.ends_at)}
              </Detail>
              <Detail Icon={MapPin} label="Address">
                {booking.address_text}
              </Detail>
              {booking.notes && (
                <Detail Icon={StickyNote} label="Notes">
                  {booking.notes}
                </Detail>
              )}
              {booking.actions.length > 0 && (
                <div className="border-t border-slate-100 pt-4">
                  <BookingActions booking={booking} />
                </div>
              )}
            </section>
            <Timeline booking={booking} />
          </div>
          <aside className="self-start rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
            <h2 className="mb-4 font-semibold text-slate-900">Price</h2>
            <PriceBreakdown
              lines={booking.price_lines}
              totalPaise={booking.total_paise}
            >
              The price agreed when the booking was made.
            </PriceBreakdown>
            {asProvider && (
              <p className="mt-4 flex justify-between rounded-lg bg-emerald-50 px-3 py-2 text-sm font-semibold text-emerald-800">
                <span>You earn</span>
                <span>{formatRupees(booking.provider_earning_paise ?? 0)}</span>
              </p>
            )}
          </aside>
        </div>
      </div>
    </div>
  );
}

function Detail({
  Icon,
  label,
  children,
}: {
  Icon: typeof MapPin;
  label: string;
  children: ReactNode;
}) {
  return (
    <div className="flex gap-3">
      <Icon className="mt-0.5 size-5 shrink-0 text-slate-400" aria-hidden />
      <div>
        <p className="text-xs font-medium tracking-wide text-slate-500 uppercase">
          {label}
        </p>
        <p className="text-slate-900">{children}</p>
      </div>
    </div>
  );
}

function Timeline({ booking }: { booking: Booking }) {
  return (
    <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
      <h2 className="font-semibold text-slate-900">History</h2>
      <ol className="mt-4 space-y-4 border-l border-slate-200 pl-5">
        {booking.events.map((event) => (
          <li key={event.at + event.to_status} className="relative">
            <span
              className="absolute top-1.5 -left-[1.6rem] size-2.5 rounded-full bg-brand-500 ring-4 ring-white"
              aria-hidden
            />
            <p className="text-sm text-slate-900">
              {STATUSES[event.to_status].happened} by the {event.party}
            </p>
            <p className="text-xs text-slate-500">{formatMoment(event.at)}</p>
            {event.note && (
              <p className="mt-1 text-sm text-slate-600">“{event.note}”</p>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}
