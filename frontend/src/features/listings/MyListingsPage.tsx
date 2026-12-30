import { PackageOpen, Pencil, Plus } from "lucide-react";
import { Link } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { formError } from "../../lib/forms";
import { HoursReminder } from "../availability/WorkingHours";
import { useOwnProvider } from "../provider/hooks";
import {
  settingsOf,
  useOwnListings,
  useSaveListing,
  type OwnListing,
} from "./hooks";
import { bookingTerms, priceLabel } from "./pricing";

/** The services a provider offers, with a switch to pause each one. */
export function MyListingsPage() {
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
        Set up your provider profile before you add services.{" "}
        <Link to="/provider/profile" className="font-semibold underline">
          Set it up now
        </Link>
      </Alert>
    );
  }
  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Your services
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            What customers can book you for, and at what price.
          </p>
        </div>
        <Link
          to="/provider/listings/new"
          className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-brand-700"
        >
          <Plus className="size-4" aria-hidden />
          Add a service
        </Link>
      </div>
      {provider.status !== "verified" && (
        <Alert tone="notice">
          Customers will see your services once our team has verified you.
        </Alert>
      )}
      <HoursReminder />
      <ListingRows />
    </section>
  );
}

function ListingRows() {
  const { data: listings, error } = useOwnListings();

  if (error) return <Alert tone="error">{formError(error, [])}</Alert>;
  if (!listings) return null;
  if (listings.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
        <PackageOpen className="mx-auto size-8 text-slate-400" aria-hidden />
        <p className="mt-3 font-medium text-slate-900">No services yet</p>
        <p className="mt-1 text-sm text-slate-600">
          Add your first service so customers can book you.
        </p>
      </div>
    );
  }
  return (
    <ul className="divide-y divide-slate-200 overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
      {listings.map((listing) => (
        <ListingRow key={listing.id} listing={listing} />
      ))}
    </ul>
  );
}

function ListingRow({ listing }: { listing: OwnListing }) {
  const save = useSaveListing(listing.id);
  const { amount, per } = priceLabel(listing);
  const toggleLabel = listing.is_active ? "Pause" : "Resume";

  return (
    <li className="flex flex-wrap items-center gap-4 p-5">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="font-semibold text-slate-900">{listing.title}</h3>
          <VisibilityBadge listing={listing} />
        </div>
        <p className="mt-1 text-sm text-slate-600">
          {listing.category.name} · {amount} {per} · {bookingTerms(listing)}
        </p>
        {save.error && (
          <p className="mt-1 text-sm text-red-600">
            {formError(save.error, [])}
          </p>
        )}
      </div>
      <div className="flex items-center gap-2">
        <button
          type="button"
          disabled={save.isPending}
          onClick={() =>
            save.mutate({
              ...settingsOf(listing),
              is_active: !listing.is_active,
            })
          }
          aria-label={`${toggleLabel} ${listing.title}`}
          className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-700 ring-1 ring-slate-300 transition-colors hover:bg-slate-50 disabled:opacity-50"
        >
          {toggleLabel}
        </button>
        <Link
          to={`/provider/listings/${listing.id}/edit`}
          aria-label={`Edit ${listing.title}`}
          className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium text-brand-700 ring-1 ring-brand-200 transition-colors hover:bg-brand-50"
        >
          <Pencil className="size-3.5" aria-hidden />
          Edit
        </Link>
      </div>
    </li>
  );
}

function VisibilityBadge({ listing }: { listing: OwnListing }) {
  const [label, colours] = listing.is_visible
    ? ["Live", "bg-emerald-50 text-emerald-700 ring-emerald-200"]
    : listing.is_active
      ? ["Not shown yet", "bg-amber-50 text-amber-800 ring-amber-200"]
      : ["Paused", "bg-slate-100 text-slate-600 ring-slate-200"];
  return (
    <span
      className={`rounded-full px-2 py-0.5 text-xs font-medium ring-1 ${colours}`}
    >
      {label}
    </span>
  );
}
