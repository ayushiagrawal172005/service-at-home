import {
  BadgeCheck,
  CalendarClock,
  ChevronRight,
  Clock,
  MapPin,
} from "lucide-react";
import { Link, useParams } from "react-router";
import { useListing } from "./hooks";
import { bookingTerms, priceLabel } from "./pricing";

/** Everything a customer needs to decide on one service. */
export function ListingPage() {
  const { listingId = "" } = useParams();
  const { data: listing } = useListing(listingId);

  if (!listing) {
    return (
      <p role="status" className="py-28 text-center text-sm text-slate-500">
        Loading…
      </p>
    );
  }

  const { amount, per } = priceLabel(listing);
  const { provider, category } = listing;
  return (
    <div className="flex-1 bg-slate-50">
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-12">
        <nav
          aria-label="Breadcrumb"
          className="flex items-center gap-1.5 text-sm text-slate-500"
        >
          <Link to="/search" className="hover:text-slate-900">
            All services
          </Link>
          <ChevronRight className="size-4" aria-hidden />
          <Link
            to={`/search?category=${category.slug}`}
            className="hover:text-slate-900"
          >
            {category.name}
          </Link>
        </nav>
        <div className="mt-6 grid gap-8 lg:grid-cols-[1fr_22rem]">
          <article className="space-y-6">
            <div>
              <h1 className="text-3xl font-bold tracking-tight text-slate-900">
                {listing.title}
              </h1>
              <p className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm text-slate-600">
                <span className="flex items-center gap-1.5">
                  <MapPin className="size-4" aria-hidden />
                  {listing.city}
                </span>
                <span className="flex items-center gap-1.5">
                  <Clock className="size-4" aria-hidden />
                  {bookingTerms(listing)}
                </span>
              </p>
            </div>
            <section className="rounded-2xl bg-white p-6 shadow-xs ring-1 ring-slate-200">
              <h2 className="font-semibold text-slate-900">
                About this service
              </h2>
              <p className="mt-2 leading-relaxed whitespace-pre-line text-slate-600">
                {listing.description}
              </p>
            </section>
            <section className="flex items-center gap-4 rounded-2xl bg-white p-6 shadow-xs ring-1 ring-slate-200">
              <span className="flex size-12 shrink-0 items-center justify-center rounded-full bg-emerald-50 text-emerald-600">
                <BadgeCheck className="size-6" aria-hidden />
              </span>
              <div className="min-w-0 flex-1">
                <p className="font-semibold text-slate-900">
                  {provider.display_name}
                </p>
                <p className="text-sm text-slate-600">
                  {provider.title} · {provider.years_experience} years
                  experience
                </p>
              </div>
              <Link
                to={`/providers/${provider.id}`}
                className="shrink-0 text-sm font-semibold text-brand-600 hover:text-brand-700"
              >
                View profile
              </Link>
            </section>
          </article>
          <aside className="self-start rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 lg:sticky lg:top-24">
            <p>
              <span className="text-3xl font-bold text-slate-900">
                {amount}
              </span>{" "}
              <span className="text-slate-500">{per}</span>
            </p>
            <p className="mt-2 text-sm text-slate-600">
              {bookingTerms(listing)}
            </p>
            <button
              type="button"
              disabled
              className="mt-6 w-full rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white opacity-60"
            >
              Request booking
            </button>
            <p className="mt-3 flex items-start gap-2 text-xs text-slate-500">
              <CalendarClock className="size-4 shrink-0" aria-hidden />
              Online booking opens soon. You will see the full price before you
              confirm.
            </p>
          </aside>
        </div>
      </div>
    </div>
  );
}
