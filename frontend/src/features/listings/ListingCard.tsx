import { BadgeCheck, Clock, MapPin } from "lucide-react";
import { Link } from "react-router";
import type { Listing } from "./hooks";
import { bookingTerms, priceLabel } from "./pricing";

/** One search result; the whole card opens the service. */
export function ListingCard({ listing }: { listing: Listing }) {
  const { amount, per } = priceLabel(listing);
  const { provider } = listing;
  return (
    <li className="relative flex flex-col gap-4 rounded-2xl bg-white p-5 shadow-xs ring-1 ring-slate-200 transition hover:shadow-md hover:ring-brand-200 sm:flex-row sm:items-start">
      <div className="min-w-0 flex-1">
        <p className="text-xs font-semibold tracking-wide text-brand-600 uppercase">
          {listing.category.name}
        </p>
        <h3 className="mt-1 text-lg font-semibold text-slate-900">
          <Link
            to={`/services/${listing.id}`}
            className="after:absolute after:inset-0 after:rounded-2xl focus-visible:outline-none focus-visible:after:ring-2 focus-visible:after:ring-brand-600"
          >
            {listing.title}
          </Link>
        </h3>
        <p className="mt-1 flex items-center gap-1.5 text-sm text-slate-700">
          <BadgeCheck className="size-4 text-emerald-600" aria-hidden />
          {provider.display_name}
          <span className="text-slate-400">·</span>
          <span className="text-slate-500">
            {provider.years_experience} years experience
          </span>
        </p>
        <p className="mt-2 line-clamp-2 text-sm text-slate-600">
          {listing.description}
        </p>
        <p className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
          <span className="flex items-center gap-1">
            <MapPin className="size-3.5" aria-hidden />
            {listing.city}
          </span>
          <span className="flex items-center gap-1">
            <Clock className="size-3.5" aria-hidden />
            {bookingTerms(listing)}
          </span>
        </p>
      </div>
      <p className="shrink-0 sm:text-right">
        <span className="block text-xl font-bold text-slate-900">{amount}</span>
        <span className="text-sm text-slate-500">{per}</span>
      </p>
    </li>
  );
}
